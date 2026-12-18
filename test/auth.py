from core.test import RC, ApiClient

async def fetch_captcha(client):
  await client.post("/auth/captcha/send", {"type": "sms", "destination": "18618301948", "purpose": "signup"})

async def signin(client):
  payload = {"account": "18618301948", "password": "12345678"}
  rc = await client.post("/auth/signin", payload)
  print(rc)
  client.update_headers({"Authorization": f"Bearer {rc.get('data', {}).get('access_token')}"})
  return rc.get("code")

async def signup_consumer(client):
  payload = {
    "account": "18618301948",
    "nickname": "QIANG",
    "mobile": "18618301948",
    "password": "12345678",
    "code": input("PLEASE INPUT CAPTCHA: ")
  }
  rc = await client.post("/auth/signup/consumer", payload)
  print(rc)
  return rc.get("code")


async def signup_partner(client):
  payload = {
    "account": "18618301948",
    "nickname": "QIANG",
    "mobile": "18618301948",
    "password": "12345678",
    "code": input("PLEASE INPUT CAPTCHA: "),
    "sponsor_code": "AAAAA",
    #"parent_id": Optional[int] = Field(None, description="放置节点父级ID(若不填则默认放在推荐人名下)")
    #"position": Optional[PositionEnum] = Field(None, description="放置在父节点的左区还是右区 (L/R)")
    #"package_id": Optional[int] = Field(None, description="预选购套套餐ID")
  }
  rc = await client.post("/auth/signup/partner", payload)
  print(rc)
  return rc.get("code")

async def refresh_token(client):
  rc = await client.post("/auth/refresh-token")
  print(rc)
  return rc.get("code")

async def reset_pwd(client):
  payload = {
    "account": "18618301948",
    "destination": "18618301948",
    "password": "12345679",
    "code": input("PLEASE INPUT CAPTCHA: ")
  }
  rc = await client.post("/auth/password/reset", payload)
  print(rc)
  return rc.get("code")

async def change_pwd(client):
  payload = {
    "credential": "12345679",
    "password": "12345678",
  }
  rc = await client.post("/auth/password/change", payload)
  print(rc)
  return rc.get("code")

async def pay_verify(client):
  payload = {
    "password": "12345679",
  }
  rc = await client.post("auth/pay-pass/verify", payload)
  print(rc)
  return rc.get("code")

async def change_pay_pwd(client):
  payload = {
    "credential": "12345678",
    "password": "12345679",
  }
  rc = await client.post("/auth/pay-pass/change", payload)
  print(rc)
  return rc.get("code")

async def signout(client):
  rc = await client.post("/auth/signout")
  print(rc)
  return rc.get("code")

async def test_main():
  client = ApiClient(base_url="http://127.0.0.1:8000")
  async with client:
    await fetch_captcha(client)
    await signup_partner(client)
    await signup_consumer(client)
    await signin(client)
    await refresh_token(client)
    #await me(client)
    await reset_pwd(client)
    await change_pwd(client)
    await pay_verify(client)
    await change_pay_pwd(client)
    await pay_verify(client)
    await signout(client)
    await refresh_token(client)
    return RC.OK
