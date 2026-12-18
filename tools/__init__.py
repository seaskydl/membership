def decode():
    from core.hashidsvc import id_service
    code = input("PLEASE INPUT INVITE CODE: ")
    print(f"USER ID FOR CODE {code} IS {id_service.decode(code)}")

def encode():
    from core.hashidsvc import id_service
    id = input("PLEASE INPUT ID TO BE ENCODE: ")
    print(f"CODE FOR USER ID({id}) IS {id_service.encode(int(id))}")
