from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import settings
#from .jwts import UseJwtMiddleware
#from .realip import UseRealIPMiddleware
#from .desec import UseDesecMiddleware
#from .headers import UseTimeMiddleware

def mountMiddlewares(app: FastAPI):
  # 添加耗时请求中间件
  # app.add_middleware(UseTimeMiddleware)

  #app.add_middleware(UseDesecMiddleware)

  # 添加JWT验证中间件
  #app.add_middleware(UseJwtMiddleware)
  #app.add_middleware(UseRealIPMiddleware)

  #CORS中间件
  app.add_middleware(
      CORSMiddleware,
      allow_origins=settings.CORS_ORIGINS , # 允许的来源，可以是字符串、字符串列表，或通配符 "*"
      allow_credentials=True, # 是否允许携带凭证（例如，使用 HTTP 认证、Cookie 等）
      allow_methods=["*"],    # 允许的 HTTP 方法，可以是字符串、字符串列表，或通配符 "*"
      allow_headers=["*"],    # 允许的 HTTP 头信息，可以是字符串、字符串列表，或通配符 "*"
      expose_headers=["*"],   # 允许前端访问的额外响应头，可以是字符串、字符串列表
      max_age=600,            # 请求的缓存时间，以秒为单位
    )
