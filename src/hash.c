/*
 * hash.c -- Hiện thực hàm băm MD5 (RFC 1321), tự chứa
 * Project : Parallel Password Brute Force Simulator
 * Tác giả : Nguyễn Thanh Cương (TV1)
 */
#include "hash.h"

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define LROT(x, c) (((x) << (c)) | ((x) >> (32 - (c))))

/* Xử lý một khối 64 byte, cập nhật trạng thái h0..h3. */
static void md5_process(const unsigned char *p, uint32_t h[4]) {
    static const uint32_t S[64] = {
        7,12,17,22, 7,12,17,22, 7,12,17,22, 7,12,17,22,
        5, 9,14,20, 5, 9,14,20, 5, 9,14,20, 5, 9,14,20,
        4,11,16,23, 4,11,16,23, 4,11,16,23, 4,11,16,23,
        6,10,15,21, 6,10,15,21, 6,10,15,21, 6,10,15,21
    };
    static const uint32_t K[64] = {
        0xd76aa478u,0xe8c7b756u,0x242070dbu,0xc1bdceeeu,
        0xf57c0fafu,0x4787c62au,0xa8304613u,0xfd469501u,
        0x698098d8u,0x8b44f7afu,0xffff5bb1u,0x895cd7beu,
        0x6b901122u,0xfd987193u,0xa679438eu,0x49b40821u,
        0xf61e2562u,0xc040b340u,0x265e5a51u,0xe9b6c7aau,
        0xd62f105du,0x02441453u,0xd8a1e681u,0xe7d3fbc8u,
        0x21e1cde6u,0xc33707d6u,0xf4d50d87u,0x455a14edu,
        0xa9e3e905u,0xfcefa3f8u,0x676f02d9u,0x8d2a4c8au,
        0xfffa3942u,0x8771f681u,0x6d9d6122u,0xfde5380cu,
        0xa4beea44u,0x4bdecfa9u,0xf6bb4b60u,0xbebfbc70u,
        0x289b7ec6u,0xeaa127fau,0xd4ef3085u,0x04881d05u,
        0xd9d4d039u,0xe6db99e5u,0x1fa27cf8u,0xc4ac5665u,
        0xf4292244u,0x432aff97u,0xab9423a7u,0xfc93a039u,
        0x655b59c3u,0x8f0ccc92u,0xffeff47du,0x85845dd1u,
        0x6fa87e4fu,0xfe2ce6e0u,0xa3014314u,0x4e0811a1u,
        0xf7537e82u,0xbd3af235u,0x2ad7d2bbu,0xeb86d391u
    };

    uint32_t M[16];
    for (int j = 0; j < 16; j++) {
        M[j] =  (uint32_t)p[j*4]
             | ((uint32_t)p[j*4+1] << 8)
             | ((uint32_t)p[j*4+2] << 16)
             | ((uint32_t)p[j*4+3] << 24);
    }

    uint32_t A = h[0], B = h[1], C = h[2], D = h[3];
    for (int j = 0; j < 64; j++) {
        uint32_t F;
        int g;
        if (j < 16)      { F = (B & C) | (~B & D);        g = j; }
        else if (j < 32) { F = (D & B) | (~D & C);        g = (5*j + 1) & 15; }
        else if (j < 48) { F = B ^ C ^ D;                 g = (3*j + 5) & 15; }
        else             { F = C ^ (B | ~D);              g = (7*j) & 15; }

        F = F + A + K[j] + M[g];
        A = D; D = C; C = B;
        B = B + LROT(F, S[j]);
    }
    h[0] += A; h[1] += B; h[2] += C; h[3] += D;
}

void password_hash(const char *s, unsigned char out[MD5_DIGEST_LEN]) {
    const unsigned char *msg = (const unsigned char *)(s ? s : "");
    uint64_t len = 0;
    while (msg[len]) len++;                 /* strlen */
    uint64_t bitlen = len * 8ULL;

    uint32_t h[4] = { 0x67452301u, 0xefcdab89u, 0x98badcfeu, 0x10325476u };

    /* Các khối 64 byte đầy đủ */
    uint64_t i = 0;
    for (; i + 64 <= len; i += 64)
        md5_process(msg + i, h);

    /* Khối cuối: dữ liệu còn lại + 0x80 + padding + độ dài (little-endian) */
    unsigned char block[64];
    size_t rem = (size_t)(len - i);         /* 0..63 */
    memset(block, 0, 64);
    memcpy(block, msg + i, rem);
    block[rem] = 0x80;

    if (rem >= 56) {                        /* không đủ chỗ cho 8 byte độ dài */
        md5_process(block, h);
        memset(block, 0, 64);
    }
    for (int j = 0; j < 8; j++)
        block[56 + j] = (unsigned char)((bitlen >> (8*j)) & 0xff);
    md5_process(block, h);

    for (int j = 0; j < 4; j++) {
        out[j*4+0] = (unsigned char)( h[j]        & 0xff);
        out[j*4+1] = (unsigned char)((h[j] >> 8)  & 0xff);
        out[j*4+2] = (unsigned char)((h[j] >> 16) & 0xff);
        out[j*4+3] = (unsigned char)((h[j] >> 24) & 0xff);
    }
}

void md5_to_hex(const unsigned char digest[MD5_DIGEST_LEN], char *out) {
    static const char hexd[] = "0123456789abcdef";
    for (int j = 0; j < MD5_DIGEST_LEN; j++) {
        out[j*2]   = hexd[(digest[j] >> 4) & 0xf];
        out[j*2+1] = hexd[digest[j] & 0xf];
    }
    out[MD5_DIGEST_LEN * 2] = '\0';
}
