from passlib.context import CryptContext

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def gen_user_id(username: str) -> str:
    import hashlib
    return hashlib.sha1(username.encode('utf-8')).hexdigest()[:24]
