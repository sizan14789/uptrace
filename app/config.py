from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    env: str
    frontend_url: str

    sender_mail: str
    sender_mail_pass: str
    receiver_mail: str

    auth_password: str

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


# initializing the setting object
settings = Settings()
