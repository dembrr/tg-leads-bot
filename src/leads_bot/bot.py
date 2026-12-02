import logging
from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from leads_bot.config import Config
from leads_bot.models import Lead
from leads_bot.storage import LeadStorage
from leads_bot.validation import COMMENT_LIMIT, NAME_LIMIT, clean_text, normalize_phone


class LeadForm(StatesGroup):
    name = State()
    phone = State()
    service = State()
    comment = State()


def build_lead(
    data: dict[str, str], user_id: int, username: str | None, now: datetime
) -> Lead:
    return Lead(
        created_at=now.astimezone(UTC),
        user_id=user_id,
        username=username,
        name=data["name"],
        phone=data["phone"],
        service=data["service"],
        comment=data.get("comment", ""),
    )


def build_router(cfg: Config, storage: LeadStorage) -> Router:
    router = Router()
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")

    contact_keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Отправить номер", request_contact=True)]],
        resize_keyboard=True,
    )
    service_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=service, callback_data=f"svc:{index}")]
            for index, service in enumerate(cfg.services)
        ]
    )

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await state.set_state(LeadForm.name)
        await message.answer(
            "Привет! Оставьте заявку — это займёт минуту.\nКак вас зовут?",
            reply_markup=ReplyKeyboardRemove(),
        )

    @router.message(Command("cancel"))
    async def cancel(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Заявка отменена. /start — начать заново.",
            reply_markup=ReplyKeyboardRemove(),
        )

    @router.message(LeadForm.name)
    async def ask_phone(message: Message, state: FSMContext) -> None:
        name = clean_text(message.text or "", NAME_LIMIT)
        if name is None:
            await message.answer("Напишите, пожалуйста, ваше имя.")
            return
        await state.update_data(name=name)
        await state.set_state(LeadForm.phone)
        await message.answer(
            "Отправьте свой номер телефона или введите его.",
            reply_markup=contact_keyboard,
        )

    @router.message(LeadForm.phone)
    async def ask_service(message: Message, state: FSMContext) -> None:
        raw_phone = message.text or ""
        if message.contact is not None:
            if message.from_user is None or message.contact.user_id != message.from_user.id:
                await message.answer("Отправьте, пожалуйста, свой номер телефона.")
                return
            raw_phone = message.contact.phone_number

        phone = normalize_phone(raw_phone)
        if phone is None:
            await message.answer("Не похоже на номер. Пример: +7 999 123-45-67")
            return
        await state.update_data(phone=phone)
        await state.set_state(LeadForm.service)
        await message.answer("Выберите услугу.", reply_markup=service_keyboard)

    @router.callback_query(LeadForm.service, F.data.startswith("svc:"))
    async def ask_comment(callback: CallbackQuery, state: FSMContext) -> None:
        index_text = (callback.data or "").removeprefix("svc:")
        if not isinstance(callback.message, Message) or not (
            index_text.isascii() and index_text.isdecimal()
        ):
            await callback.answer()
            return
        index = int(index_text)
        if not 0 <= index < len(cfg.services):
            await callback.answer()
            return

        await state.update_data(service=cfg.services[index])
        await state.set_state(LeadForm.comment)
        await callback.answer()
        # Replace the buttons with the chosen service so the chat shows what was picked.
        await callback.message.edit_text(f"Услуга: {cfg.services[index]}", reply_markup=None)
        await callback.message.answer(
            "Добавьте комментарий или отправьте /skip.",
            reply_markup=ReplyKeyboardRemove(),
        )

    @router.message(LeadForm.comment, F.text)
    @router.message(LeadForm.comment, Command("skip"))
    async def finish(
        message: Message, state: FSMContext, bot: Bot, command: CommandObject | None = None
    ) -> None:
        user = message.from_user
        if user is None:
            return
        comment = "" if command else clean_text(message.text or "", COMMENT_LIMIT) or ""
        data = await state.update_data(comment=comment)
        lead = build_lead(data, user.id, user.username, datetime.now(UTC))

        try:
            await storage.save(lead)
        except Exception as error:
            logging.error("Could not save lead (%s)", type(error).__name__)
            await state.clear()
            await message.answer("Не получилось сохранить заявку, попробуйте позже.")
            return

        await state.clear()
        await message.answer("Спасибо! Заявка принята, скоро свяжемся.")
        username = f"@{lead.username}" if lead.username else "имя пользователя не указано"
        summary = (
            "Новая заявка\n"
            f"Пользователь: {lead.user_id} ({username})\n"
            f"Имя: {lead.name}\n"
            f"Телефон: {lead.phone}\n"
            f"Услуга: {lead.service}\n"
            f"Комментарий: {lead.comment or '—'}"
        )
        for admin_id in cfg.admin_ids:
            try:
                await bot.send_message(admin_id, summary, parse_mode=None)
            except Exception as error:
                logging.error("Could not notify an admin (%s)", type(error).__name__)

    return router
