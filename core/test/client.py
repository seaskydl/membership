import aiohttp
from urllib.parse import urljoin
from core.test import RC

def join_url(base_url: str, path: str) -> str:
    # 确保 base_url 以 / 结尾，path 移除开头的 /，防止 urljoin 的路径覆盖机制
    if not base_url.endswith("/"):
        base_url += "/"
    return urljoin(base_url, path.lstrip("/"))

class ApiClient(object):
  def __init__(self, *, base_url=None, session=None, headers={}):
    self.session = session
    self.base_url = base_url
    self.headers = headers

  async def __aenter__(self):
    if self.session is None:
      self.session = aiohttp.ClientSession(base_url=self.base_url, headers=self.headers)
    return self

  async def __aexit__(self, exc_type, exc_val, exc_tb):
    if self.session:
        await self.session.close()

  def update_headers(self, headers):
    self.headers = self.headers or {}
    self.headers.update(headers)
    if self.session is not None:
       self.session.headers.update(headers)

  async def get(self, url, params={}, session=None, headers=None):
    try:
        # 自定义请求头（如果需要）
        headers = self.headers or {
            "Authorization": "Bearer your_token_here",
            "Custom-Header": "value",
        }
        async with (session or self.session).get(
                url=url, params=params, headers=headers
            ) as response:

          # 校验响应状态码
          if response.status == 200:
              # 解析返回的 JSON 数据
              result = await response.json()
              #print("响应内容（JSON）:", result)
              return {
                  "code": RC.OK,
                  "msg": "ok",
                  "data": result
              }
          else:
              # 如果返回非 200，可以按文本方式读取错误信息
              error_text = await response.text()
              #print("请求失败，响应内容:", error_text)
              return {
                  "code": RC.ERR,
                  "msg": "ERR ret",
                  "data": error_text
              }
    except Exception as e:
      return {
        "code": RC.ERR,
        "msg": "ERR ret",
        "data": str(e)
      }


  async def post(self, url, payload={}, session=None, headers=None):
      try:
        # 自定义请求头（如果需要）
        headers = self.headers or {
            "Authorization": "Bearer your_token_here",
            "Custom-Header": "value",
            "Connection": "close"
        }
        async with (session or self.session).post(
            url=url, json=payload, headers=headers
            ) as response:

          # 校验响应状态码
          if response.status == 200:
              # 解析返回的 JSON 数据
              result = await response.json()
              #print("响应内容（JSON）:", result)
              return {
                  "code": RC.OK,
                  "msg": "ok",
                  "data": result
              }
          else:
              # 如果返回非 200，可以按文本方式读取错误信息
              error_text = await response.text()
              #print("请求失败，响应内容:", error_text)
              return {
                  "code": RC.ERR,
                  "msg": "ERR ret",
                  "data": error_text
              }
      except Exception as e:
        return {
          "code": RC.ERR,
          "msg": "ERR ret",
          "data": str(e)
        }

  async def put(self, url, payload={}, session=None, headers=None):
      try:
        # 自定义请求头（如果需要）
        headers = self.headers or {
            "Authorization": "Bearer your_token_here",
            "Custom-Header": "value",
            "Connection": "close"
        }
        async with (session or self.session).put(
            url=url, json=payload, headers=headers
            ) as response:

          # 校验响应状态码
          if response.status == 200:
              # 解析返回的 JSON 数据
              result = await response.json()
              #print("响应内容（JSON）:", result)
              return {
                  "code": RC.OK,
                  "msg": "ok",
                  "data": result
              }
          else:
              # 如果返回非 200，可以按文本方式读取错误信息
              error_text = await response.text()
              #print("请求失败，响应内容:", error_text)
              return {
                  "code": RC.ERR,
                  "msg": "ERR ret",
                  "data": error_text
              }
      except Exception as e:
        return {
          "code": RC.ERR,
          "msg": "ERR ret",
          "data": str(e)
        }

__all__ = ['ApiClient']