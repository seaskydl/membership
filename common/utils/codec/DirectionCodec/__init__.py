class DirectionCodec(object):

    # =====================================================================
    # 🛠️ 1. 核心高阶算法：500层方向链二进制位图压缩与解包引擎
    # =====================================================================
    @staticmethod
    def pack(existing_bytes: bytes, new_bit: int, total_layers: int) -> bytes:
        """
        【位图压缩引擎】将最新的左(0)/右(1)方向Bit，精准追加到现有的二进制流末尾。
        支持 500 层无限追加，不浪费 1 个 Bit 的空间。

        existing_bytes: 数据库里读出来的现有 bytes 流
        new_bit: 最底层新人的方向，0代表L，1代表R
        total_layers: 当前新人在树中的【总层数】（从1开始算起）
        """
        # 转换为可变的字节数组
        byte_arr = bytearray(existing_bytes)

        # 计算当前新方向应该落在哪一个字节（Byte）和哪一个二进制位（Bit）上
        # 比如第 9 层，应该落在第 2 个字节的最高位
        target_byte_index = (total_layers - 1) // 8
        target_bit_index = 7 - ((total_layers - 1) % 8) # 从左向右（高位到低位）排布

        # 如果当前字节数组长度不够，说明跨越到了新的字节，自动补齐 0x00
        if len(byte_arr) <= target_byte_index:
            byte_arr.append(0x00)

        # 如果新方向是右（1），通过位或（|）操作将对应的 Bit 置为 1；如果是左（0）则保持 0
        if new_bit == 1:
            byte_arr[target_byte_index] |= (1 << target_bit_index)

        return bytes(byte_arr)

    @staticmethod
    def unpack(binary_bytes: bytes, total_layers: int) -> list:
        """
        【位图解包引擎】将数据库读取出的二进制流还原为前端可读的 ['L', 'R'...] 字符串方向数组
        """
        if not binary_bytes:
            return []

        directions = []
        for i in range(total_layers):
            byte_idx = i // 8
            bit_idx = 7 - (i % 8)

            # 提取指定字节并按位右移，过滤出目标 Bit 的状态
            bit = (binary_bytes[byte_idx] >> bit_idx) & 1
            directions.append('R' if bit == 1 else 'L')

        return directions
