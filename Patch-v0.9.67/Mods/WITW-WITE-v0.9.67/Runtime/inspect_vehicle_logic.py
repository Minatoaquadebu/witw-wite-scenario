import capstone

base = 0xe10000
start = 0x1000
code = bytearray(3312886)
code[0x185805:0x1858ac] = bytes.fromhex('69c2e80200008945cc8bf869c2e80200008b807cff67058945dc69c2e80200008b9080ff67058b45dc2b87d8ff67058b7dc02bc23bc38955e08bd30f4ed02bcb8d047f8955c4c1e0078988cca237058b4ddc83f9017c418b7dcc8b55ec8b87d8ff67050345e08b7dc03bc17d2b8b4dc48d047f8b7dcc2bd9c1e007018fd8ff67050198d0a237058b7dc069c2dc0000000188f48cae04eb0c8d047fc1e0070198d0a237058b4de4')
code[0x18a7a0:0x18a7a6] = bytes.fromhex('558bec83ec24')
code[0x18e270:0x18e276] = bytes.fromhex('558bec83ec4c')
code[0x18e922:0x18e983] = bytes.fromhex('8bbb80ff67058b8b7cff67053bf97d512bcfb867666666f7e90fbf8b0c006805c1fa028bf2c1ee1f03f233d2e85d6e19003bc67e2c0fbf8b0c0068058d04378bd6898380ff6705f7dae8406e19006945f4dc00000001b0e08cae0401b0f48cae04')
code[0x18e9c4:0x18e9cb] = bytes.fromhex('0fb786dc000000')
code[0x18ef4e:0x18ef57] = bytes.fromhex('ff45ec81c634010000')
code[0x22c6f0:0x22c6f5] = bytes.fromhex('66837efa05')
code[0x2a85b0:0x2a85b6] = bytes.fromhex('558bec83ec14')
code[0x2bc451:0x2bc458] = bytes.fromhex('01843ec4000000')
code[0x2bdede:0x2bdee3] = bytes.fromhex('e8cd780600')
code[0x328a2b:0x328a31] = bytes.fromhex('85c07f7e33c9')
code[0x328cef:0x328cf6] = bytes.fromhex('66898e0e006805')
code = bytes(code)
