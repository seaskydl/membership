from hashids import Hashids
from typing import Optional

class HashidService:
    def __init__(self, salt: str = "default_secret_salt", min_length: int = 7):
        """
        初始化邀请码服务
        :param salt: 自定义密钥盐值（不同盐值生成的邀请码完全不同且互不通用）
        :param min_length: 邀请码最小长度，默认 7 位
        """
        # 使用去掉了易混淆字符（如 O, 0, I, 1, L）的 32 位大写字符集

        self.alphabet = "8F2K9D3X7B6Q1A4C5E0G5H6J7L8M9N0P"
        self.hashids = Hashids(
            salt=salt,
            min_length=min_length,
            alphabet=self.alphabet
        )

    def encode(self, id: int) -> str:
        """
        将 User ID 转换为邀请码
        :param user_id: 整数形式的用户 ID
        :return: 7位以上邀请码字符串
        """
        if not isinstance(id, int) or id < 0:
            raise ValueError("id 必须为正整数")
        return self.hashids.encode(id)

    def decode(self, code: str) -> Optional[int]:
        """
        解密邀请码还原 User ID
        :param code: 邀请码字符串
        :return: 还原后的 id，若邀请码非法/伪造则返回 None
        """
        if not code or not isinstance(code, str):
            return None

        decoded = self.hashids.decode(code.strip())
        # 解出来为空元组，说明是伪造或非法邀请码
        if not decoded:
            return None
        return decoded[0]

    #The following 2 function end with "_with_sum" will limit the id space to 32^(min_length-2), be careful
    def encode_with_sum(self, id: int) -> str:
        """加密: ID 转 邀请码(带校验)"""
        if not isinstance(id, int) or id < 0:
            raise ValueError("user_id 必须为正整数")

        check_num = (id * 13) % 100
        return self.hashids.encode(id, check_num)


    def decode_with_sum(self, code: str) -> int:
        """解密：邀请码 转 ID(如果乱填，解出来为空数组)(带校验)"""
        if not code or not isinstance(code, str):
            return None

        decoded = self.hashids.decode(code)
        # 必须解出 2 个数字，且第二个数字符合校验公式
        if not decoded or len(decoded) < 2:
            return None  # 格式/乱填拦截

        user_id, check_num = decoded[0], decoded[1]
        if check_num != (user_id * 13) % 100:
            return None  # 伪造码二次拦截

        return user_id

# 实例化一个全局单例（方便其他模块直接引用）
id_service = HashidService(salt="your_app_secret_key_2026")

def test_invite_code():
    # 测试用例：涵盖边界值、小数值、大数值
    test_ids = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100, 9999, 10086, 1000000, 99999999, 100000000]

    print("=== 开始测试邀请码生成与还原 ===")
    all_passed = True

    for original_id in test_ids:
        # 1. 生成邀请码
        code = id_service.encode(original_id)

        # 2. 解密还原 ID
        decoded_id = id_service.decode(code)

        # 3. 比对结果
        is_pass = (original_id == decoded_id)
        if not is_pass:
            all_passed = False

        print(f"ID: {original_id:<8} -> 邀请码: {code:<7} -> 解密ID: {(decoded_id or ''):<8} | 结果: {'✅ 成功' if is_pass else '❌ 失败'}")

    print("\n=== 开始测试非法邀请码拦截 ===")
    fake_codes = ["AAAAAA", "X9K3A1Z", "1234567", ""]
    for fake_code in fake_codes:
        result = id_service.decode(fake_code)
        is_intercepted = (result is None)
        print(f"伪造邀请码: {fake_code:<8} -> 解密结果: {str(result):<5} | 拦截验证: {'✅ 拦截成功' if is_intercepted else '❌ 未能拦截'}")

    print("\n==============================")
    if all_passed:
        print("🎉 所有加解密测试通过！")
    else:
        print("⚠️ 存在未通过的测试项，请检查算法代码。")


# 执行测试
if __name__ == "__main__":
    test_invite_code()
