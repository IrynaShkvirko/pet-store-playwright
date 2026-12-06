from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    petstore_url: str = "https://petstore.swagger.io"
    petstore_api_prefix_path: str = "/v2"
    petstore_swagger_url: str = "https://petstore.swagger.io/v2/swagger.json"
    # Defaults are the public demo server's accounts; set real ones via env vars or .env, never in code.
    petstore_admin_username: str = "admin"
    petstore_admin_password: str = "admin"
    petstore_user_username: str = "user"
    petstore_user_password: str = "user"

    @property
    def base_url(self) -> str:
        prefix = self.petstore_api_prefix_path.strip("/")
        return f"{self.petstore_url.rstrip('/')}/{prefix}/"


settings = Settings()
