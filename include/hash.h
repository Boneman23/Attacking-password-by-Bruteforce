/*
 * hash.h -- Hàm băm mật khẩu dùng CHUNG cho toàn project (MD5)
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 *
 * Cả module Sequential (TV1) lẫn Parallel (TV2) đều phải dùng CÙNG hàm băm
 * này, nếu không hash của ứng viên sẽ không bao giờ khớp target_hash.
 *
 * Dùng MD5 (RFC 1321), tự hiện thực, không cần thư viện ngoài (OpenSSL).
 * Digest MD5 dài 16 byte (128 bit).
 */
#ifndef HASH_H
#define HASH_H

#define MD5_DIGEST_LEN 16

/* Tính MD5 của chuỗi s (kết thúc '\0'), ghi 16 byte digest vào out.
   s == NULL được coi như chuỗi rỗng. Kết quả tất định. */
void password_hash(const char *s, unsigned char out[MD5_DIGEST_LEN]);

/* Chuyển 16 byte digest thành chuỗi hex 32 ký tự + '\0' (out >= 33 byte).
   Dùng để in ra / ghi vào báo cáo. */
void md5_to_hex(const unsigned char digest[MD5_DIGEST_LEN], char *out);

#endif /* HASH_H */
