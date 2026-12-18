class Base36Codec:
    """
    高性能 36 进制（0-9, A-Z）编码与解码工具类。
    专门用于压缩多层二叉树中由自增主键 ID 组成的绝对路径串（placement_path_b36）。
    """
    # 36进制的标准字符集（共36个字符）
    CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    @classmethod
    def encode(cls, number: int) -> str:
        """
        【正向编码】将 10 进制正整数 ID 转换为压缩的 36 进制字符串
        """
        if not isinstance(number, int) or number < 0:
            raise ValueError("Base36 编码的目标必须是正整数")

        if number == 0:
            return "0"

        base36 = ""
        while number > 0:
            # divmod 会同时返回 商（用于下一次循环）和 余数（当前位置的字符索引）
            number, i = divmod(number, 36)
            base36 = cls.CHARS[i] + base36

        return base36

    @classmethod
    def decode(cls, base36_str: str) -> int:
        """
        【反向解码】将 36 进制字符串精准还原为 10 进制数字 ID
        """
        if not base36_str:
            raise ValueError("解码的 36 进制字符串不能为空")

        # 💡 Python 官方底层由 C 语言实现的 int() 函数天生完美支持最高 36 进制的反向解析
        # 运行速度极快，无需手动写循环乘方，性能拉满
        return int(base36_str.upper(), 36)
