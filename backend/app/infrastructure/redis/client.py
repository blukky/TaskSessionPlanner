from redis import Redis


def build_redis_client(redis_dsn: str) -> Redis:
    return Redis.from_url(redis_dsn, decode_responses=True)
