from sqlalchemy import select
from sqlalchemy.orm import scoped_session

from common import JWT_PRIVATE_KEY, JWT_EXPIRE_HOURS
from config import config_manager
from dao.BaseDAO import BaseDAO
from dao.pojo import AppInfo
from util import JWTUtil


class AppInfoDAO(BaseDAO):

    # 生成token
    # 参数 app_key app_secret
    # 返回值 字典 token expire_hours app_id
    def create_token(self, app_key: str, app_secret: str) -> dict:

        def _query_app_info(session: scoped_session):
            # 1) 先根据app_key查询app_info表中是否有记录
            stmt = select(AppInfo).where(AppInfo.app_key == app_key)  # select * from app_info where app_key = ?
            app_info = session.execute(stmt).scalars().first()

            # 2) 如果没查到, 说明此key对应的记录不存在
            if app_info is None:
                raise Exception("生成token失败，app_key不存在")

            # 3) 如果查到了, 需要对比查到的app_secret跟我们传入app_secret
            if app_info.app_secret != app_secret:
                raise Exception("生成token失败，app_secret错误")

            # 4) 认证成功，生成token(唯一性 无敏感 不要太多)
            data = {"app_id": app_info.id, "app_key": app_key, "name": app_info.name}
            token = JWTUtil.create_token(data, config_manager.get(JWT_PRIVATE_KEY),
                                         config_manager.get(JWT_EXPIRE_HOURS))

            # 5) 组装返回结果
            return {
                "token": token,
                "expire_hours": config_manager.get(JWT_EXPIRE_HOURS),
                "app_id": app_info.id
            }

        return self._execute(_query_app_info)


app_info_dao = AppInfoDAO()
if __name__ == '__main__':
    # 测试
    print(app_info_dao.create_token("ddd8c127b3c1baa5f2ca7280d287a102", "5ca5087fd74a5afd5cb1cad3016e4980"))