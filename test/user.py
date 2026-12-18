from core.test import RC, ApiClient
from test.auth import fetch_captcha, signin, signout

async def me(client):
  rc = await client.get("/user/me")
  print(rc)
  return rc.get("code")

async def update_me(client):
  payload = {
    "email": "aurastell91@gmail.com"
  }
  rc = await client.put("/user/me", payload)
  print(rc)
  return rc.get("code")

async def get_invite_code(client):
  rc = await client.get("/partner/invite-code")
  print(rc)
  return rc.get("code")

async def get_invite_card(client):
  rc = await client.get("/partner/invite-card")
  print(rc)
  return rc.get("code")

async def get_team_tree(client):
  rc = await client.get("/partner/team-tree")
  print(rc)
  return rc.get("code")

async def get_direct_referrals(client):
  payload = {
    "page": 1,
    "page_size": 10
  }
  rc = await client.get("/partner/direct-referrals", payload)
  print(rc)
  return rc.get("code")

async def get_placement_tree(client):
  payload = {
    "depth": 3,
  }
  rc = await client.get("/partner/placement-tree", payload)
  print(rc)
  return rc.get("code")

async def get_performance(client):
  rc = await client.get("/partner/performance")
  print(rc)
  return rc.get("code")

async def get_bonus_pool(client):
  rc = await client.get("/leader/bonus-pool")
  print(rc)
  return rc.get("code")

async def get_bonus_overview(client):
  rc = await client.get("/leader/bonus-overview")
  print(rc)
  return rc.get("code")

async def get_team_analytics(client):
  rc = await client.get("/leader/team-analytics")
  print(rc)
  return rc.get("code")

async def test_main():
  client = ApiClient(base_url="http://127.0.0.1:8000")
  async with client:
    await fetch_captcha(client)
    await signin(client)

    #put your code here
    await me(client)
    await update_me(client)

    await get_invite_code(client)
    await get_invite_card(client)
    await get_team_tree(client)
    await get_direct_referrals(client)
    await get_placement_tree(client)
    await get_performance(client)

    await get_bonus_pool(client)
    await get_bonus_overview(client)
    await get_team_analytics(client)

    await signout(client)
    return RC.OK
