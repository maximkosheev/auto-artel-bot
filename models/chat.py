from models import LoggerableModel


class ChatMessage(LoggerableModel):
    message_telegram_id: int
    reply_to_message_telegram_id: int | None = None
    text: str
    media: list[str] | None = None

    def __str__(self):
        return (f"message_telegram_id: {self.message_telegram_id},"
                f"reply_to_message_telegram_id: {self.reply_to_message_telegram_id}"
                f"text: {self.text}"
                f"media: array of {len(self.media) if self.media is not None else None} items")

    def get_log_str(self):
        return '{' + (f"\"message_telegram_id\": {self.message_telegram_id},"
                      f"\"reply_to_message_telegram_id\": {self.reply_to_message_telegram_id},"
                      f"\"text\": {self.text},"
                      f"\"media\": [<array of {len(self.media) if self.media is not None else None} items>]") + '}'


class CreateChatMessageRequest(LoggerableModel):
    client_id: int
    message: ChatMessage

    def get_log_str(self):
        return '{' + (f"\"client_id\": {self.client_id}, "
                      f"\"message\": {self.message.get_log_str() if self.message else None}") + '}'


class UpdateChatMessageRequest(LoggerableModel):
    text: str | None = None
    telegram_id: int | None = None

    def get_log_str(self):
        return '{' + (f"\"text\": {self.text}, "
                      f"\"telegram_id\": {self.telegram_id}") + '}'

