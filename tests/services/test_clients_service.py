import unittest
from unittest.mock import patch, AsyncMock

from aiohttp import ClientResponse

from exceptions import AutoArtelHttpException
from models.client import CreateClientRequest, UpdateProfileRequest
from services.clients_service import (
    ClientsService,
    DETAIL_PATH,
    REGISTER_PATH,
    UPDATE_PROFILE_PATH,
)


class TestClientService(unittest.IsolatedAsyncioTestCase):

    @patch("services.clients_service.JWTAuthInterceptor", new=AsyncMock)
    async def test_register(self):
        service = ClientsService()
        mock_auth_client = service.auth_client
        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 201
        mock_auth_client.post.return_value = mock_response
        request = CreateClientRequest(name="Client", phone="79999999999", telegram_id=123)

        result = await service.register(request)

        mock_auth_client.post.assert_called_once_with(REGISTER_PATH, body=request)
        self.assertTrue(result)

    @patch("services.clients_service.JWTAuthInterceptor", new=AsyncMock)
    async def test_update_profile(self):
        service = ClientsService()
        mock_auth_client = service.auth_client
        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 200
        mock_auth_client.patch.return_value = mock_response
        request = UpdateProfileRequest(name="New name")

        result = await service.update_profile(7, request)

        mock_auth_client.patch.assert_called_once_with(
            UPDATE_PROFILE_PATH,
            path_params={"pk": 7},
            body=request,
        )
        self.assertTrue(result)

    @patch("services.clients_service.JWTAuthInterceptor", new=AsyncMock)
    async def test_get_by_telegram_id(self):
        self.service = ClientsService()
        self.mock_auth_client = self.service.auth_client

        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 200
        mock_response.json.return_value = {
            "id": 1,
            "name": "ClientName1",
            "telegram_id": 12345,
            "phone": "79999999999",
            "vehicle_list": [
                {
                    "vin": "1234567890",
                    "manufacture": "Manufacture1",
                    "model": "Model1",
                    "year": 2000
                }
            ]
        }
        self.mock_auth_client.get.return_value = mock_response
        telegram_id = 3

        # when
        result = await self.service.get_by_telegram_id(telegram_id)

        # then
        self.mock_auth_client.get.assert_called_once_with(
            DETAIL_PATH, path_params={'telegram_id': telegram_id}
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.name, "ClientName1")
        self.assertEqual(result.telegram_id, 12345)
        self.assertEqual(result.phone, "79999999999")
        self.assertEqual(len(result.vehicle_list), 1)
        self.assertEqual(result.vehicle_list[0].vin, "1234567890")
        self.assertEqual(result.vehicle_list[0].manufacture, "Manufacture1")
        self.assertEqual(result.vehicle_list[0].model, "Model1")
        self.assertEqual(result.vehicle_list[0].year, 2000)

    @patch("services.clients_service.JWTAuthInterceptor", new=AsyncMock)
    async def test_get_by_telegram_id_error_response(self):
        self.service = ClientsService()
        self.mock_auth_client = self.service.auth_client

        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 504
        self.mock_auth_client.get.return_value = mock_response
        telegram_id = 3

        # when
        with self.assertRaises(AutoArtelHttpException) as e:
            await self.service.get_by_telegram_id(telegram_id)

        # then
        self.mock_auth_client.get.assert_called_once_with(
            DETAIL_PATH, path_params={'telegram_id': telegram_id}
        )
        self.assertEqual(str(e.exception), "Server response with error")
