from typing import Optional

from pydantic import BaseModel

from models import LoggerableModel


class Vehicle(LoggerableModel):
    vin: str | None = None
    manufacture: str | None = None
    model: str | None = None
    year: int | None = None

    def get_log_str(self):
        return '{' + (f"\"vin\": {self.vin}, "
                      f"\"manufacture\": {self.manufacture}"
                      f"\"model\": {self.model}"
                      f"\"year\": {self.year}") + '}'


class CreateVehicleRequest(LoggerableModel):
    client_telegram_id: int
    vehicle: Vehicle

    def get_log_str(self):
        return '{' + (f"\"client_telegram_id\": {self.client_telegram_id}, "
                      f"\"vehicle\": {self.vehicle.get_log_str()}") + '}'


class Client(BaseModel):
    id: int
    name: str
    telegram_id: int | None = None
    phone: str | None = None
    vehicle_list: list[Vehicle] | None = None

    def has_any_vehicle(self):
        return self.vehicle_list is not None and len(self.vehicle_list) > 0


class CreateClientRequest(LoggerableModel):
    name: str
    phone: str
    telegram_id: int

    def get_log_str(self):
        return '{' + (f"\"name\": {self.name}, "
                      f"\"phone\": {self.phone}"
                      f"\"telegram_id\": {self.telegram_id}") + '}'


class UpdateProfileRequest(LoggerableModel):
    name: str | None = None
    phone: str | None = None

    def get_log_str(self):
        return '{' + (f"\"name\": {self.name}, "
                      f"\"phone\": {self.phone}") + '}'
