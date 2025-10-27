# 📚 Documentation - DNS Resolver (Phần Mềm Phân Giải Tên Miền)

## 📋 Tổng Quan

Đây là một **DNS Resolver đơn giản** được implement từ đầu bằng Python, không sử dụng thư viện DNS có sẵn. Chương trình giao tiếp trực tiếp với DNS Server thông qua **UDP Socket** và xử lý **DNS Protocol** theo chuẩn **RFC 1035**.

### 🎯 Mục Đích
- Học cách hoạt động của **DNS Protocol** ở tầng thấp
- Hiểu cấu trúc **DNS Message Format**
- Thực hành **Socket Programming** và **Binary Data Processing**
- Phân giải tên miền (domain name) thành địa chỉ IP (IPv4)

---

## 🔑 Keywords & Key Concepts

| Keyword | Mô Tả |
|---------|--------|
| **DNS (Domain Name System)** | Hệ thống phân giải tên miền thành địa chỉ IP |
| **UDP (User Datagram Protocol)** | Giao thức tầng transport, connectionless |
| **Socket Programming** | Lập trình mạng sử dụng socket API |
| **Binary Protocol** | Giao thức truyền dữ liệu dạng nhị phân |
| **struct.pack/unpack** | Chuyển đổi giữa Python objects và C structs (binary data) |
| **DNS Query** | Gói tin yêu cầu phân giải tên miền |
| **DNS Response** | Gói tin trả lời chứa thông tin IP |
| **A Record** | Bản ghi DNS ánh xạ domain → IPv4 |
| **Label Format** | Định dạng mã hóa tên miền trong DNS |
| **Name Compression** | Kỹ thuật nén tên miền bằng con trỏ (pointer) |

---

## 🏗️ Kiến Trúc Chương Trình

```
┌─────────────────────────────────────────┐
│         USER INPUT (domain name)        │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│   encode_domain_name()                  │
│   - Chuyển "google.com" → binary format │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│   build_dns_query()                     │
│   - Tạo DNS Header (12 bytes)           │
│   - Tạo DNS Question                    │
│   - Kết hợp thành gói tin hoàn chỉnh    │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│   resolve_domain()                      │
│   ├─ Gửi query qua UDP Socket           │
│   ├─ Nhận response từ DNS Server        │
│   ├─ Parse DNS Header                   │
│   ├─ Validate Response                  │
│   └─ Extract IP addresses từ Answer     │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│   OUTPUT: Danh sách địa chỉ IPv4        │
└─────────────────────────────────────────┘
```

---

## 🔬 Các Kỹ Thuật Được Sử Dụng

### 1️⃣ **DNS Label Format Encoding**

Tên miền được mã hóa theo format đặc biệt của DNS:

```
Ví dụ: "google.com"
       ↓
Binary: [6]google[3]com[0]
       0x06 'g' 'o' 'o' 'g' 'l' 'e' 0x03 'c' 'o' 'm' 0x00
```

**Quy tắc:**
- Mỗi label (phần giữa các dấu chấm) được đặt trước bởi 1 byte chỉ độ dài
- Kết thúc bằng byte null (0x00)
- Mỗi label tối đa 63 ký tự

**Code implementation:**
```python
def encode_domain_name(domain_name):
    encoded = b''
    for part in domain_name.split('.'):
        length = len(part)
        encoded += struct.pack('!B', length) + part.encode('ascii')
    encoded += b'\x00'  # Null terminator
    return encoded
```

---

### 2️⃣ **DNS Message Format (RFC 1035)**

#### **DNS Query Message Structure:**

```
 0  1  2  3  4  5  6  7  8  9  10 11 12 13 14 15
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                      ID                       |  Transaction ID
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|QR|   Opcode  |AA|TC|RD|RA|   Z    |   RCODE   |  Flags
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                    QDCOUNT                    |  Question Count
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                    ANCOUNT                    |  Answer Count
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                    NSCOUNT                    |  Authority Count
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                    ARCOUNT                    |  Additional Count
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                   QUESTION                    |
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
```

**Header Fields (12 bytes):**
- **ID** (2 bytes): Transaction ID để match request/response
- **Flags** (2 bytes): 
  - `QR`: Query (0) hay Response (1)
  - `RD`: Recursion Desired (1 = yêu cầu DNS server truy vấn đệ quy)
  - `RCODE`: Response Code (0 = success, 3 = NXDOMAIN)
- **QDCOUNT** (2 bytes): Số lượng questions
- **ANCOUNT** (2 bytes): Số lượng answers
- **NSCOUNT** (2 bytes): Số lượng authority records
- **ARCOUNT** (2 bytes): Số lượng additional records

---

### 3️⃣ **Binary Data Processing với struct Module**

**struct.pack()** - Chuyển Python data → binary:
```python
# Format: '!' = network byte order (big-endian)
#         'H' = unsigned short (2 bytes)
#         'I' = unsigned int (4 bytes)

header = struct.pack('!HHHHHH',
    transaction_id,  # H: 2 bytes
    0x0100,          # H: Flags
    1,               # H: QDCOUNT
    0, 0, 0)         # H H H: AN/NS/AR counts
```

**struct.unpack()** - Chuyển binary → Python data:
```python
# Parse response header
response_header = struct.unpack('!HHHHHH', response[:12])
resp_id, flags, qd_count, an_count, ns_count, ar_count = response_header
```

**Format Characters:**
| Char | C Type | Python Type | Size |
|------|--------|-------------|------|
| `B` | unsigned char | int | 1 byte |
| `H` | unsigned short | int | 2 bytes |
| `I` | unsigned int | int | 4 bytes |
| `!` | Network order (big-endian) | - | - |

---

### 4️⃣ **UDP Socket Programming**

DNS sử dụng **UDP port 53** (không có TCP handshake):

```python
# Tạo UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(5)  # Timeout 5 giây

# Gửi query
sock.sendto(query_packet, (DNS_SERVER, DNS_PORT))

# Nhận response (max 512 bytes cho DNS over UDP)
response, _ = sock.recvfrom(512)
```

**Lưu ý:**
- UDP là connectionless → không đảm bảo gói tin đến nơi
- DNS over UDP giới hạn **512 bytes** (theo RFC 1035)
- Nếu response > 512 bytes → cần dùng TCP hoặc EDNS0

---

### 5️⃣ **DNS Name Compression**

DNS sử dụng **pointer compression** để giảm kích thước message:

```
Thay vì lặp lại "google.com", dùng pointer:
- 0xC00C: Con trỏ trỏ đến offset 12 (byte thứ 12 trong message)
```

**Cách nhận biết:**
- 2 bit đầu = `11` (0xC0xx) → đây là pointer
- 14 bit còn lại = offset trong message

**Code implementation:**
```python
name_pointer = struct.unpack('!H', response[current_offset:current_offset+2])[0]
if (name_pointer & 0xC000) == 0xC000:
    # Đây là compressed name (pointer)
    current_offset += 2
```

---

### 6️⃣ **Resource Record (RR) Parsing**

Mỗi Answer trong DNS response có format:

```
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                     NAME                      |  (variable)
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                     TYPE                      |  2 bytes
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                     CLASS                     |  2 bytes
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                     TTL                       |  4 bytes
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                   RDLENGTH                    |  2 bytes
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
|                     RDATA                     |  RDLENGTH bytes
+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
```

**Parsing code:**
```python
# Parse RR header (10 bytes)
rr_data_header = struct.unpack('!HHIH', response[current_offset:current_offset+10])
#                                ^^^^
#                                TYPE CLASS TTL RDLENGTH
#                                H(2) H(2)  I(4) H(2)

rr_type, rr_class, rr_ttl, rd_length = rr_data_header
```

**⚠️ Lỗi phổ biến:**
- RDLENGTH là **2 bytes (H)**, KHÔNG phải 4 bytes (L)
- Nếu dùng sai format `'!HHIL'` sẽ gây lỗi `struct.error: unpack requires a buffer of 12 bytes`

---

## 🔄 Luồng Hoạt động Chi Tiết

### **Phase 1: Chuẩn Bị Query**

```
1. User nhập: "google.com"
2. encode_domain_name("google.com")
   → b'\x06google\x03com\x00'
3. build_dns_query()
   - Tạo random Transaction ID
   - Pack Header: [ID][Flags][1 question][0 answers]
   - Thêm encoded domain name
   - Thêm QTYPE=1 (A), QCLASS=1 (IN)
   → Binary query packet (khoảng 29 bytes)
```

### **Phase 2: Network Communication**

```
4. Tạo UDP socket
5. Gửi query packet → 8.8.8.8:53
6. Đợi response (timeout 5s)
7. Nhận response packet (≤ 512 bytes)
8. Đóng socket
```

### **Phase 3: Parse Response**

```
9. Unpack Header (12 bytes):
   - Kiểm tra Transaction ID khớp
   - Kiểm tra RCODE = 0 (no error)
   - Đọc ANCOUNT (số lượng answers)

10. Skip Question Section:
    - Tìm byte 0x00 kết thúc tên miền
    - Skip thêm 4 bytes (QTYPE + QCLASS)

11. Parse Answer Section (lặp ANCOUNT lần):
    - Skip NAME (2 bytes pointer)
    - Parse RR header (10 bytes)
    - Nếu TYPE = 1 (A record):
      • Đọc 4 bytes IP
      • Convert binary → "x.x.x.x"
      • Thêm vào danh sách
```

### **Phase 4: Output**

```
12. Trả về list của IP addresses
13. Hiển thị kết quả cho user
```

---

## 📊 Ví Dụ Thực Tế

### **Input:**
```
Nhập tên miền: google.com
```

### **DNS Query Packet (Hex):**
```
# Header (12 bytes)
AB CD           # Transaction ID (random)
01 00           # Flags: RD=1
00 01           # QDCOUNT = 1
00 00           # ANCOUNT = 0
00 00           # NSCOUNT = 0
00 00           # ARCOUNT = 0

# Question
06 67 6F 6F 67 6C 65    # "google"
03 63 6F 6D             # "com"
00                      # Null terminator
00 01                   # QTYPE = A (1)
00 01                   # QCLASS = IN (1)
```

### **DNS Response Packet (Simplified):**
```
# Header
AB CD           # Same Transaction ID
81 80           # Flags: QR=1 (response), RD=1, RA=1
00 01           # QDCOUNT = 1
00 01           # ANCOUNT = 1 (có 1 answer)
00 00 00 00     # NS/AR = 0

# Question (echoed back)
...

# Answer
C0 0C           # NAME: pointer to offset 12
00 01           # TYPE = A
00 01           # CLASS = IN
00 00 00 3C     # TTL = 60 seconds
00 04           # RDLENGTH = 4
8E FA B7 6E     # RDATA = 142.250.183.110
```

### **Output:**
```
=== Kết Quả Phân Giải Tên Miền ===
Tên miền: google.com
Địa chỉ IP (IPv4):
- 142.250.183.110
```

---

## ⚙️ Constants và Configurations

```python
DNS_SERVER = '8.8.8.8'     # Google Public DNS
DNS_PORT = 53              # Standard DNS port

# Record Types
QTYPE_A = 1               # IPv4 address
QTYPE_AAAA = 28           # IPv6 address (chưa support)
QTYPE_CNAME = 5           # Canonical name (chưa support)

# Class
QCLASS_IN = 1             # Internet class

# Flags
FLAGS_QUERY = 0x0100      # RD=1, QR=0
```

---

## 🚨 Error Handling

### **1. Network Errors**
```python
except socket.timeout:
    # DNS server không phản hồi trong 5s
except Exception as e:
    # Lỗi socket/network khác
```

### **2. DNS Errors (RCODE)**
| RCODE | Meaning | Mô Tả |
|-------|---------|--------|
| 0 | NOERROR | Thành công |
| 1 | FORMERR | Lỗi định dạng query |
| 2 | SERVFAIL | DNS server gặp lỗi |
| 3 | NXDOMAIN | Tên miền không tồn tại |
| 4 | NOTIMP | Query type không được hỗ trợ |
| 5 | REFUSED | Server từ chối truy vấn |

### **3. Validation**
- Transaction ID mismatch → bỏ qua response
- RCODE ≠ 0 → báo lỗi DNS
- Parse error → trả về empty list

---

## 🔧 Limitations (Hạn Chế)

1. **Chỉ hỗ trợ A records** (IPv4)
   - Không có AAAA (IPv6), CNAME, MX, TXT, etc.

2. **Không xử lý truncation**
   - Nếu response > 512 bytes → bị cắt
   - Cần implement DNS over TCP hoặc EDNS0

3. **Name compression đơn giản**
   - Chỉ xử lý pointer 2 bytes
   - Không xử lý tên không nén trong Answer

4. **Không có caching**
   - Mỗi query đều gửi lên DNS server
   - Không tận dụng TTL

5. **Hardcoded DNS server**
   - Không đọc từ system DNS config

6. **Không retry**
   - UDP có thể mất gói → nên có retry logic

---

## 🎓 Kiến Thức Liên Quan

### **Network Protocols**
- **DNS**: Application layer protocol (OSI Layer 7)
- **UDP**: Transport layer (OSI Layer 4)
- **IP**: Network layer (OSI Layer 3)

### **Data Encoding**
- **ASCII encoding** cho domain labels
- **Big-endian (network byte order)** cho numbers
- **Binary encoding** cho protocol

### **Programming Concepts**
- Socket programming
- Binary data manipulation
- Protocol implementation
- Error handling
- State machine (parsing)

---

## 📚 References

- **RFC 1035**: Domain Names - Implementation and Specification
  - https://www.rfc-editor.org/rfc/rfc1035
  
- **RFC 1034**: Domain Names - Concepts and Facilities
  - https://www.rfc-editor.org/rfc/rfc1034

- **DNS Query Tool**: dig, nslookup, host

- **Wireshark**: Để capture và phân tích DNS packets

---

## 🚀 Future Enhancements (Cải Tiến Tương Lai)

### **Phase 1: Basic Improvements**
- [ ] Thêm input validation (regex cho domain)
- [ ] Thêm support cho nhiều DNS servers
- [ ] Implement retry logic
- [ ] Thêm logging (thay vì print)
- [ ] Decode RCODE thành error messages

### **Phase 2: Feature Additions**
- [ ] Support AAAA records (IPv6)
- [ ] Support CNAME records
- [ ] Support MX records (mail server)
- [ ] Support TXT records
- [ ] Command-line arguments

### **Phase 3: Advanced Features**
- [ ] DNS caching với TTL
- [ ] EDNS0 support
- [ ] DNS over TCP fallback
- [ ] Concurrent queries
- [ ] DNSSEC validation
- [ ] DNS over HTTPS (DoH)
- [ ] DNS over TLS (DoT)

---

## 🧪 Testing Examples

```bash
# Test với các domain phổ biến
google.com       → 142.250.xxx.xxx
facebook.com     → 157.240.xxx.xxx
github.com       → 140.82.xxx.xxx
youtube.com      → 172.217.xxx.xxx

# Test với subdomain
www.google.com
mail.google.com
drive.google.com

# Test error cases
thisdoesnotexist123456.com  → NXDOMAIN (RCODE=3)
```

---

## 💡 Tips & Best Practices

1. **Sử dụng Wireshark** để debug DNS packets
2. **So sánh với dig command**: `dig @8.8.8.8 google.com`
3. **Test với nhiều DNS servers**: 8.8.8.8, 1.1.1.1, 208.67.222.222
4. **Kiểm tra TTL** để hiểu DNS caching
5. **Đọc RFC 1035** để hiểu sâu về DNS protocol

---

## 👨‍💻 Author Notes

Chương trình này được thiết kế cho **mục đích học tập** và hiểu rõ cách DNS hoạt động ở tầng thấp. 

**Không nên sử dụng trong production** vì:
- Thiếu nhiều features
- Không robust như các thư viện DNS chuyên nghiệp (dnspython, etc.)
- Không có comprehensive error handling

Tuy nhiên, đây là một **excellent learning tool** để:
- ✅ Hiểu DNS protocol
- ✅ Học socket programming
- ✅ Thực hành binary data processing
- ✅ Đọc và implement RFC

---

## 📞 Support

Nếu gặp vấn đề:
1. Kiểm tra kết nối internet
2. Test với `ping 8.8.8.8`
3. So sánh với `nslookup` hoặc `dig`
4. Capture packets với Wireshark
5. Đọc error messages carefully

---

**Last Updated:** October 2025  
**Version:** 1.0  
**Language:** Python 3.x

