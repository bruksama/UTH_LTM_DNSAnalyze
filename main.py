import socket
import struct
import random

# DNS của Google
DNS_SERVER = '8.8.8.8'
DNS_PORT = 53

# Loại bản ghi (Record Type)
# A: IPv4 address
QTYPE_A = 1
# IN: Internet class
QCLASS_IN = 1

# Cờ (Flags) - Chỉ truy vấn đệ quy
# QR=0 (Query), Opcode=0 (Standard Query), AA=0, TC=0, RD=1 (Recursion Desired)
FLAGS_QUERY = 0x0100

def encode_domain_name(domain_name):
    """
    Mã hóa tên miền thành định dạng nén của DNS (label format).
    Ví dụ: 'google.com' -> b'\x06google\x03com\x00'
    """
    encoded = b''
    for part in domain_name.split('.'):
        # Độ dài của nhãn (label) là 1 byte, theo sau là các ký tự.
        length = len(part)
        if length > 63:
            raise ValueError("Phần tên miền quá dài")
            
        encoded += struct.pack('!B', length) + part.encode('ascii')
        
    # Kết thúc bằng byte 0x00
    encoded += b'\x00'
    return encoded

def build_dns_query(domain_name, query_type=QTYPE_A, query_class=QCLASS_IN):
    """
    Xây dựng gói tin truy vấn DNS (Header + Question).
    """
    # 1. HEADER (12 bytes)
    # ID: Ngẫu nhiên để theo dõi phản hồi
    transaction_id = random.getrandbits(16)
    
    # Flags: Thiết lập cờ truy vấn tiêu chuẩn với yêu cầu đệ quy (RD)
    # QDCOUNT: 1 truy vấn
    header = struct.pack('!HHHHHH',
                         transaction_id,  # ID
                         FLAGS_QUERY,     # Flags
                         1,               # QDCOUNT (Questions)
                         0,               # ANCOUNT (Answers)
                         0,               # NSCOUNT (Authority RRs)
                         0)               # ARCOUNT (Additional RRs)
    
    # 2. QUESTION (Tên miền đã mã hóa + QTYPE + QCLASS)
    encoded_name = encode_domain_name(domain_name)
    
    # QTYPE (16-bit) và QCLASS (16-bit)
    question_suffix = struct.pack('!HH', query_type, query_class)
    
    # Gói tin hoàn chỉnh
    query_packet = header + encoded_name + question_suffix
    return transaction_id, query_packet

def resolve_domain(domain_name):
    """
    Thực hiện truy vấn DNS và trả về danh sách địa chỉ IP.
    """
    # 1. Chuẩn bị gói tin truy vấn
    transaction_id, query_packet = build_dns_query(domain_name)
    
    # 2. Lập trình Socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(5)  # Thiết lập timeout 5 giây
        
        # Gửi gói tin
        sock.sendto(query_packet, (DNS_SERVER, DNS_PORT))
        
        # Nhận phản hồi (tối đa 512 bytes cho UDP)
        response, _ = sock.recvfrom(512)
        
    except socket.timeout:
        print("Lỗi: Hết thời gian chờ phản hồi từ DNS server.")
        return []
    except Exception as e:
        print(f"Lỗi Socket/Mạng: {e}")
        return []
    finally:
        sock.close()

    # 3. Giải mã Header Phản hồi (12 bytes)
    response_header = struct.unpack('!HHHHHH', response[:12])
    resp_id, resp_flags, qd_count, an_count, ns_count, ar_count = response_header

    # Kiểm tra ID và RCode
    if resp_id != transaction_id:
        print("Cảnh báo: ID giao dịch không khớp. Phản hồi không hợp lệ.")
        return []
        
    # RCODE (Response Code) nằm ở 4 bit cuối của Flags
    rcode = resp_flags & 0x0F
    if rcode != 0:
        print(f"Lỗi DNS (RCODE={rcode}): Không thể phân giải tên miền.")
        return []

    # 4. Bỏ qua Question Section
    # Phần này phức tạp vì tên miền có độ dài thay đổi. 
    # Ta phải tìm điểm kết thúc của tên miền đã mã hóa + 4 bytes (QTYPE/QCLASS)
    offset = 12 # Bắt đầu sau Header
    
    # Bỏ qua tên miền (sử dụng độ dài của tên miền đã mã hóa + 1 byte 0x00)
    # Cách đơn giản hơn: Tìm byte 0x00 đầu tiên sau Header, rồi nhảy thêm 4 byte.
    while response[offset] != 0:
        offset += response[offset] + 1
    offset += 1 # Bỏ qua byte 0x00 kết thúc
    
    offset += 4 # Bỏ qua QTYPE và QCLASS

    # 5. Giải mã Answer Section
    ip_addresses = []
    current_offset = offset
    
    for i in range(an_count):
        # Bắt đầu Resource Record (RR)
        # Tên (có thể nén)
        # Loại, Lớp, TTL, Chiều dài dữ liệu, Dữ liệu
        
        # Bỏ qua trường Tên (thường là 2 bytes con trỏ nén 0xC00C)
        name_pointer = struct.unpack('!H', response[current_offset:current_offset+2])[0]
        if (name_pointer & 0xC000) == 0xC000:
            current_offset += 2
        else:
            # Xử lý tên không nén (rất hiếm trong Answer)
            print("Cảnh báo: Gặp tên không nén trong Answer, bỏ qua bản ghi.")
            return []
            
        # 10 bytes: TYPE (2), CLASS (2), TTL (4), RDLENGTH (2)
        rr_data_header = struct.unpack('!HHIH', response[current_offset:current_offset+10])
        rr_type, rr_class, rr_ttl, rd_length = rr_data_header
        current_offset += 10 # Nhảy qua 10 bytes header này
        
        # Dữ liệu Bản ghi (RDATA)
        if rr_type == QTYPE_A: # Nếu là bản ghi A (IPv4)
            if rd_length == 4:
                # 4 bytes IP
                ip_bytes = response[current_offset:current_offset+4]
                # Chuyển 4 bytes IP thành chuỗi thập phân (dotted-decimal)
                ip_address = socket.inet_ntoa(ip_bytes)
                ip_addresses.append(ip_address)
                
        # Nhảy đến bản ghi tiếp theo (bỏ qua RDATA của bản ghi hiện tại)
        current_offset += rd_length
        
    return ip_addresses

if __name__ == "__main__":
    while True:
        target_domain = input("Nhập tên miền cần phân giải (ví dụ: example.com): ")

        if target_domain == "exit":
            break
        
        print(f"\nĐang truy vấn DNS server {DNS_SERVER} cho tên miền: {target_domain}...")
        
        ips = resolve_domain(target_domain)
        
        if ips:
            print("\n=== Kết Quả Phân Giải Tên Miền ===")
            print(f"Tên miền: {target_domain}")
            print("Địa chỉ IP (IPv4):")
            for ip in ips:
                print(f"- {ip}")
        else:
            print("\nKhông thể phân giải tên miền hoặc không tìm thấy địa chỉ IP hợp lệ.")