from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    petstore_url: str = "https://petstore.swagger.io"
    petstore_api_prefix_path: str = "/v2"
    petstore_swagger_url: str = "https://petstore.swagger.io/v2/swagger.json"

    @property
    def base_url(self) -> str:
        prefix = self.petstore_api_prefix_path.strip("/")
        return f"{self.petstore_url.rstrip('/')}/{prefix}/"


settings = Settings()
