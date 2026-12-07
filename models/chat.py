from models import LoggerableModel


class ChatMessage(LoggerableModel):
    message_telegram_id: int
    reply_to_message_telegram_id: int | None = None
    text: str
    media: list[str] | None = None

    def get_log_str(self):
        return '{' + (f"\"message_telegram_id\": {self.message_telegram_id},\n"
                      f"\"reply_to_message_telegram_id\": {self.reply_to_message_telegram_id},\n"
                      f"\"text\": {self.text},\n"
                      f"\"media\": <array of {len(self.media)} items>,\n") + '}'


class CreateChatMessageRequest(LoggerableModel):
    client_id: str
    message: ChatMessage

    def get_log_str(self):
        return '{' + (f"\"client_id\": {self.client_id}, \n"
                      f"\"message\": {self.message.get_log_str()}") + '}'
