import unittest
from unittest.mock import AsyncMock, patch

from aiohttp import ClientResponse

from models.chat import ChatMessage, CreateChatMessageRequest, UpdateChatMessageRequest
from services.chat_service import (
    CHAT_MESSAGE_PATH,
    UPDATE_CHAT_MESSAGE_PATH,
    ChatService,
)


class TestChatService(unittest.IsolatedAsyncioTestCase):

    @patch("services.chat_service.jwt_auth_interceptor", new_callable=AsyncMock)
    async def test_send_chat_message(self, mock_auth_client):
        service = ChatService()
        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 201
        mock_auth_client.post.return_value = mock_response
        message = ChatMessage(message_telegram_id=9, text="Hello")

        result = await service.send_chat_message(3, message)

        mock_auth_client.post.assert_called_once_with(
            CHAT_MESSAGE_PATH,
            body=CreateChatMessageRequest(client_id=3, message=message),
        )
        self.assertTrue(result)

    @patch("services.chat_service.jwt_auth_interceptor", new_callable=AsyncMock)
    async def test_update_chat_message_by_id(self, mock_auth_client):
        service = ChatService()
        mock_response = AsyncMock(spec=ClientResponse)
        mock_response.status = 200
        mock_auth_client.patch.return_value = mock_response
        request = UpdateChatMessageRequest(text="Edited")

        result = await service.update_chat_message(message_id=5, data=request)

        mock_auth_client.patch.assert_called_once_with(
            UPDATE_CHAT_MESSAGE_PATH,
            params={"id": 5, "telegram_id": None},
            body=request,
        )
        self.assertTrue(result)

    @patch("services.chat_service.jwt_auth_interceptor", new_callable=AsyncMock)
    async def test_update_chat_message_requires_exactly_one_identifier(self, mock_auth_client):
        service = ChatService()
        request = UpdateChatMessageRequest(text="Edited")

        with self.assertRaises(KeyError):
            await service.update_chat_message(data=request)

        with self.assertRaises(KeyError):
            await service.update_chat_message(message_id=5, message_telegram_id=9, data=request)

        mock_auth_client.patch.assert_not_called()
