import asyncio
import base64
import logging
import re
import secrets
import string
from collections import defaultdict

from aiogram import F
from aiogram import Router
from aiogram.enums import ContentType
from aiogram.filters import Command, MagicData, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from aiogram.types import Message

import keyboards
import utils
from config import PROJECT_NAME
from mappers.chat_message_mapper import ChatMessageMapper
from models.chat import ChatMessage
from models.client import Client
from services.cache_service import cache_service
from services.chat_service import chat_service
from services.clients_service import ClientsService
from services.order_service import order_service
from states import ClientProfile

logger = logging.getLogger(__name__)

client_router = Router()
client_router.message.filter(MagicData(F.client))


@client_router.message(F.content_type.not_in([ContentType.TEXT, ContentType.PHOTO]))
async def unsupported_message_type_handler(message: Message):
    await message.answer(text="В данный момент поддерживаются только тестовые сообщения и фото",
                         parse_mode="HTML",
                         reply_markup=keyboards.default_keyboard(True))


@client_router.message(Command("start"))
async def cmd_start_client(message: Message, client: Client):
    phrases = [f"Приветствую тебя <b>{client.name}</b> в системе <b>{PROJECT_NAME}</b>",
               f"Вы уже зарегистрированы. Для работы воспользуйтесь меню бота"]
    await message.answer(".\n".join(phrases),
                         parse_mode="HTML",
                         reply_markup=keyboards.default_keyboard(True))


@client_router.message(F.text.lower().contains('в начало'))
async def cmd_home(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Вы вернулись в главное меню",
                         parse_mode="HTML",
                         reply_markup=keyboards.default_keyboard(True))


@client_router.message(F.text.lower().contains('мои транспортные средства'))
async def cmd_vehicles(message: Message, client: Client):
    kb = [
        [KeyboardButton(text="🚗 Регистрация нового ТС")],
        [KeyboardButton(text="↩️ В начало")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    if client.has_any_vehicle():
        vehicle_name_list = ""
        for vehicle in client.vehicle_list:
            vehicle_name_list += f"\t - {utils.build_vehicle_name(vehicle)}\n"
        await message.answer("Вот список ваших зарегистрированных транспортных средств:\n"
                             f"{vehicle_name_list}",
                             reply_markup=keyboard,
                             parse_mode="HTML")
    else:
        await message.answer("У вас пока нет ни одного зарегистрированного ТС.\n"
                             "Воспользуйтесь меню для регистрации",
                             reply_markup=keyboard,
                             parse_mode="HTML")


@client_router.message(F.text.lower().contains('мой профиль'))
async def cmd_profile(message: Message, client: Client):
    kb = [
        [KeyboardButton(text="Изменить имя")],
        [KeyboardButton(text="Изменить телефон")],
        [KeyboardButton(text="↩️ В начало")],
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer("Вы можете изменить Ваше имя и телефон.\n"
                         f"Текущее имя: {client.name}\n"
                         f"Текущий телефон: {client.phone}",
                         reply_markup=keyboard,
                         parse_mode="HTML")


@client_router.message(StateFilter(ClientProfile), F.content_type != ContentType.TEXT)
async def profile_unsupported_message_type_handler(message: Message):
    await message.answer(text="В режиме редактирования профиля поддерживаются только текстовые сообщения.",
                         parse_mode="HTML",
                         reply_markup=keyboards.default_keyboard(True))


@client_router.message(StateFilter(ClientProfile), F.text.lower() == "отмена")
async def cmd_change_profile_cancel(message: Message, state: FSMContext, client: Client):
    await state.clear()
    await message.answer('Операция отменена',
                         parse_mode='HTML',
                         reply_markup=keyboards.default_keyboard(True))


@client_router.message(StateFilter(None), default_state, F.text.lower() == 'изменить имя')
async def cmd_change_name_init(message: Message, state: FSMContext, client: Client):
    await state.set_state(ClientProfile.change_name)
    await message.answer("Представьтесь, пожалуйста",
                         parse_mode='HTML',
                         reply_markup=keyboards.cancel_keyboard())


@client_router.message(ClientProfile.change_name)
async def cmd_change_name(message: Message, state: FSMContext, client: Client):
    await state.update_data(name=message.text)
    try:
        service = ClientsService()
        profile_data = await state.get_data()
        updated = await service.update_profile(client.id, profile={
            'name': profile_data['name']
        })
        if updated:
            await message.answer('Ваше имя успешно изменено',
                                 parse_mode='HTML',
                                 reply_markup=keyboards.default_keyboard(True))
        else:
            await message.answer('Изменить имя не получилось. Обратитесь к администратору',
                                 parse_mode='HTML',
                                 reply_markup=keyboards.default_keyboard(True))
    except Exception as ex:
        logger.error("Failed to update client profile", exc_info=ex)
        await message.answer("При обновлении профиля случилась ошибка. Попробуйте ещё раз позже.",
                             parse_mode='HTML',
                             reply_markup=keyboards.default_keyboard(True))
    finally:
        await state.clear()


@client_router.message(StateFilter(None), default_state, F.text.lower() == 'изменить телефон')
async def cmd_change_phone_init(message: Message, state: FSMContext, client: Client):
    await state.set_state(ClientProfile.change_phone)
    await message.answer("Укажите телефон для связи в формате +7XXXXXXXXXX(десять цифр)",
                         parse_mode='HTML',
                         reply_markup=keyboards.cancel_keyboard())


@client_router.message(ClientProfile.change_phone)
async def cmd_change_phone(message: Message, state: FSMContext, client: Client):
    phone_match = re.match("^\\+7\\d{10}$", message.text)
    if not phone_match:
        return await message.answer("Неверный формат. Введите номер телефона в формате +7XXXXXXXXXX(десять цифр)",
                                    parse_mode='HTML',
                                    reply_markup=keyboards.cancel_keyboard())

    await state.update_data(phone=message.text)
    try:
        service = ClientsService()
        profile_data = await state.get_data()
        updated = await service.update_profile(client.id, profile={
            'phone': profile_data['phone']
        })
        if updated:
            await message.answer('Номер телефона успешно изменено',
                                 parse_mode='HTML',
                                 reply_markup=keyboards.default_keyboard(True))
        else:
            await message.answer('Изменить номер телефона не получилось.\n'
                                 'Вероятно клиент с таким номером телефона уже зарегистрирован.\n'
                                 'Обратитесь к администратору',
                                 parse_mode='HTML',
                                 reply_markup=keyboards.default_keyboard(True))
    except Exception as ex:
        logger.error("Failed to update client profile", exc_info=ex)
        await message.answer("При обновлении профиля случилась ошибка. Попробуйте ещё раз позже.",
                             parse_mode='HTML',
                             reply_markup=keyboards.default_keyboard(True))
    finally:
        await state.clear()


@client_router.message(F.text.lower().contains('мои заказы'))
async def cmd_orders(message: Message, client: Client):
    kb = [
        [KeyboardButton(text="Новый заказ")],
        [KeyboardButton(text="↩️ В начало")]
    ]
    keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    orders = await order_service.get_all(client)
    if orders and len(orders) > 0:
        orders_info = ""
        for order in orders:
            orders_info += f"\t - {utils.build_order_info(order)}\n"
        await message.answer("Вот ваши заказы:\n"
                             f"{orders_info}",
                             parse_mode="HTML",
                             reply_markup=keyboard)
    else:
        await message.answer("У вас пока нет ни одного заказа",
                             parse_mode="HTML",
                             reply_markup=keyboard)


_album_data: dict[tuple[int, str], list[Message]] = defaultdict(list)
_album_tasks: dict[tuple[int, str], asyncio.Task] = {}


@client_router.message(F.photo & F.media_group_id)
async def album_message_handler(message: Message, client: Client):
    key = (message.chat.id, message.media_group_id)
    _album_data[key].append(message)

    task = _album_tasks.get(key, None)
    if task:
        task.cancel()

    _album_tasks[key] = asyncio.create_task(wait_album(key, client))


@client_router.message(F.photo & ~F.media_group_id)
async def single_photo_message_handler(message: Message, client: Client):
    chat_message = await prepare_photo(message)
    sent = False
    if chat_message:
        sent = await chat_service.send_chat_message(client.id, chat_message)

    if sent:
        if cache_service.check_and_set_client_chat_auto_answer_marker(message.from_user.id):
            await message.answer(text="Ваше сообщение отправлено администратору. Скоро Вам ответят, ожидайте.",
                                 parse_mode="HTML",
                                 reply_markup=keyboards.default_keyboard(True))
    else:
        await message.answer("Не удалось отправить сообщение администратору. Попробуйте позже.",
                             parse_mode="HTML",
                             reply_markup=keyboards.default_keyboard(True))


async def wait_album(key: tuple[int, str], client: Client) -> None:
    await asyncio.sleep(2)  # wait for 2 seconds for more messages of album
    messages = _album_data.pop(key, [])
    _album_tasks.pop(key, None)

    if messages:
        messages.sort(key=lambda m: m.message_id)
        await send_album(messages, client)


async def send_album(messages: list[Message], client: Client) -> None:
    if len(messages) == 0:
        return

    all_sent = True
    logger.info(f"Start sending album with {len(messages)} photos")
    for m in messages:
        if m.photo:
            chat_message = await prepare_photo(m)
            if chat_message:
                sent = await chat_service.send_chat_message(client.id, chat_message)
            else:
                sent = False
            all_sent &= sent

    major_message = messages[0]

    if all_sent:
        if not cache_service.check_and_set_client_chat_auto_answer_marker(major_message.from_user.id):
            await major_message.answer(text="Ваше сообщение отправлено администратору. Скоро Вам ответят, ожидайте.",
                                       parse_mode="HTML",
                                       reply_markup=keyboards.default_keyboard(True))
    else:
        await major_message.answer("Не удалось отправить сообщение администратору. Попробуйте позже.",
                                   parse_mode="HTML",
                                   reply_markup=keyboards.default_keyboard(True))


async def prepare_photo(message: Message) -> ChatMessage | None:
    bot = message.bot
    photo = message.photo[-1]
    try:
        logger.debug(f"Attempt to download photo with highest resolution, file_id: {photo.file_id}")
        buffer = await bot.download(photo.file_id)
        if buffer is None:
            raise RuntimeError("Download did not return buffer")
        logger.debug(f"Photo has been downloaded successfully")
        encoded_bytes = base64.b64encode(buffer.read())
        buffer.close()
        return ChatMessageMapper.to_chat_message(message, encoded_bytes)
    except Exception as e:
        logger.error(f"Error while downloading photo file_id: {photo.file_id} {e}")
        return None


@client_router.message(F.text)
async def message_to_chat(message: Message, client: Client):
    chat_message = ChatMessageMapper.to_chat_message(message)
    send = await chat_service.send_chat_message(client.id, chat_message)
    if send:
        if not cache_service.check_and_set_client_chat_auto_answer_marker(message.from_user.id):
            await message.answer("Ваше сообщение отправлено администратору. Скоро Вам ответят, ожидайте.",
                                 parse_mode="HTML",
                                 reply_markup=keyboards.default_keyboard(True))
    else:
        await message.answer("Не удалось отправить сообщение администратору. Попробуйте позже.",
                             parse_mode="HTML",
                             reply_markup=keyboards.default_keyboard(True))


@client_router.edited_message(F.text)
async def message_to_chat_edited(message: Message):
    updated = await chat_service.update_chat_message(message_telegram_id=message.message_id, data={
        'text': message.text
    })
    if not updated:
        logger.warning(f"Message telegram_id: {message.message_id} was not updated")


def generate_random_filename(length: int) -> str:
    """Generate a random filename-safe string."""
    if length <= 0:
        raise ValueError("Length must be greater than zero")

    allowed_chars = string.ascii_letters + string.digits + "-_"
    return ''.join(secrets.choice(allowed_chars) for _ in range(length))
