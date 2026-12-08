from aiogram.types import Message

from models.chat import ChatMessage


class ChatMessageMapper:

    @classmethod
    def to_chat_message(cls, telegram_message: Message, *args) -> ChatMessage:
        media = None
        if telegram_message.photo:
            if telegram_message.caption:
                text = telegram_message.caption
            else:
                text = 'Фото без подписи'
            media = args[0]
        else:
            text = telegram_message.text

        if telegram_message.reply_to_message:
            reply_to_id = telegram_message.reply_to_message.message_id
        else:
            reply_to_id = None

        chat_message = ChatMessage(**{
            'message_telegram_id': telegram_message.message_id,
            'reply_to_message_telegram_id': reply_to_id,
            'text': text,
            'media': [media] if media else None
        })
        return chat_message
