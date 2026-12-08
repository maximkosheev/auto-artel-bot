import logging

from config import config
from models.client import CreateVehicleRequest
from services.admin_service import JWTAuthInterceptor

VEHICLE_PATH = f"{config.auto_artel_api_base_url}/vehicle/"
REGISTER_PATH = VEHICLE_PATH

logger = logging.getLogger(__name__)


class VehicleService:

    def __init__(self):
        self.auth_client = JWTAuthInterceptor()

    async def register(self, vehicle: CreateVehicleRequest) -> bool:
        resp = await self.auth_client.post(REGISTER_PATH, body=vehicle)

        if resp.status == 201:
            return True
        else:
            logger.error(f"Register vehicle failed with status: {resp.status}")
            return False

