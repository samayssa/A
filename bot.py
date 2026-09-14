from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Any

from pyrogram import Client, filters, types
from pyrogram.handlers import MessageHandler


# ============================================================
# LOGGING
# ============================================================

LOG_FILE = "custom_id_bot_debug.log"

LOGGER = logging.getLogger("custom-id-bot")
LOGGER.setLevel(logging.DEBUG)

if not LOGGER.handlers:
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    LOGGER.addHandler(console_handler)
    LOGGER.addHandler(file_handler)

    LOGGER.propagate = False


# ============================================================
# BOT CONFIGURATION
# ============================================================

BOT_TOKEN_VALUE: str | None = None


IPL_TEAMS = [
    (
        "CSK",
        "6233466459670978723",
    ),
    (
        "DC",
        "6231082473648823467",
    ),
    (
        "GT",
        "6230832996178468360",
    ),
    (
        "KKR",
        "6233528822596115283",
    ),
    (
        "LSG",
        "6231206812952042824",
    ),
    (
        "MI",
        "6230762447045664130",
    ),
    (
        "PBKS",
        "6233201756541558942",
    ),
    (
        "RR",
        "6233339143955421619",
    ),
    (
        "RCB",
        "6230812285846166768",
    ),
    (
        "SRH",
        "6233038457589997162",
    ),
]


# ============================================================
# TELEGRAM BOT API DIRECT REQUEST
# ============================================================

def telegram_api_call(
    method: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Call Telegram Bot API directly.

    This is used for /look because the project is running an older
    Pyrogram version while Telegram's button icon/style fields are newer.
    """

    if not BOT_TOKEN_VALUE:
        raise RuntimeError(
            "BOT_TOKEN_VALUE is not initialized."
        )

    url = (
        "https://api.telegram.org/bot"
        f"{BOT_TOKEN_VALUE}/{method}"
    )

    data = urllib.parse.urlencode(
        {
            key: json.dumps(value)
            if isinstance(
                value,
                (dict, list),
            )
            else str(value)
            for key, value in payload.items()
        }
    ).encode(
        "utf-8"
    )

    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type":
            "application/x-www-form-urlencoded",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=20,
    ) as response:

        raw = response.read().decode(
            "utf-8"
        )

    result = json.loads(
        raw
    )

    if not result.get(
        "ok",
        False,
    ):
        raise RuntimeError(
            f"Telegram API error: {result}"
        )

    return result


# ============================================================
# /LOOK KEYBOARD
# ============================================================

def build_look_keyboard() -> dict[str, list[list[dict[str, Any]]]]:
    """
    Build the 10 IPL team buttons.

    Layout:

        CSK   DC
        GT    KKR
        LSG   MI
        PBKS  RR
        RCB   SRH

    Each button:
        - primary = blue
        - custom emoji icon
        - team short name
        - silent callback
    """

    rows: list[
        list[dict[str, Any]]
    ] = []

    current_row: list[
        dict[str, Any]
    ] = []

    for team_name, emoji_id in IPL_TEAMS:

        button = {
            "text": team_name,

            # NEW Telegram Bot API field:
            # Shows this custom emoji before the text.
            "icon_custom_emoji_id": emoji_id,

            # NEW Telegram Bot API field:
            # Blue primary button.
            "style": "primary",

            # Internal only.
            # The callback handler below silently answers it.
            "callback_data": f"look:{team_name}",
        }

        current_row.append(
            button
        )

        if len(current_row) == 2:
            rows.append(
                current_row
            )

            current_row = []

    if current_row:
        rows.append(
            current_row
        )

    return {
        "inline_keyboard": rows
    }


async def send_look_keyboard(
    message: types.Message,
) -> None:
    """
    Send the 10-team test keyboard through Telegram Bot API.
    """

    if not BOT_TOKEN_VALUE:
        await message.reply_text(
            "BOT_TOKEN is not initialized."
        )
        return

    keyboard = build_look_keyboard()

    chat_id = getattr(
        message,
        "chat",
        None,
    )

    chat_id = getattr(
        chat_id,
        "id",
        None,
    )

    if chat_id is None:
        await message.reply_text(
            "Could not determine chat ID."
        )
        return

    payload = {
        "chat_id": chat_id,
        "text": "🏏 <b>IPL TEAM OPTIONS</b>",
        "parse_mode": "HTML",
        "reply_markup": keyboard,
    }

    try:
        result = telegram_api_call(
            "sendMessage",
            payload,
        )

        LOGGER.info(
            "/LOOK SUCCESS | Telegram API message_id=%s",
            result.get(
                "result",
                {},
            ).get(
                "message_id"
            ),
        )

    except Exception:

        LOGGER.exception(
            "/LOOK FAILED"
        )

        await message.reply_text(
            "⚠️ Could not create the test buttons.\n\n"
            "Check custom_id_bot_debug.log for the Telegram API error."
        )


# ============================================================
# SILENT CALLBACK
# ============================================================

async def look_callback_handler(
    client: Client,
    callback_query: types.CallbackQuery,
) -> None:
    """
    Silently acknowledge button presses.

    No response message.
    No text edit.
    No new message.
    """

    try:

        await callback_query.answer(
            text=None,
            show_alert=False,
        )

        LOGGER.info(
            "LOOK CALLBACK | silently acknowledged | data=%r",
            getattr(
                callback_query,
                "data",
                None,
            ),
        )

    except Exception:

        LOGGER.exception(
            "LOOK CALLBACK | failed to acknowledge"
        )


# ============================================================
# BASIC MESSAGE HELPERS
# ============================================================

def get_reply_target(
    message: types.Message,
) -> types.Message | None:

    return getattr(
        message,
        "reply_to_message",
        None,
    )


def get_text_and_entities(
    message: types.Message,
) -> tuple[str, list[Any], str]:

    text = getattr(
        message,
        "text",
        None,
    )

    if text is not None:

        return (
            text,
            list(
                getattr(
                    message,
                    "entities",
                    None,
                )
                or []
            ),
            "text",
        )

    caption = getattr(
        message,
        "caption",
        None,
    )

    if caption is not None:

        return (
            caption,
            list(
                getattr(
                    message,
                    "caption_entities",
                    None,
                )
                or []
            ),
            "caption",
        )

    return (
        "",
        [],
        "none",
    )


# ============================================================
# ENTITY HELPERS
# ============================================================

def raw_entity(
    entity: Any,
) -> Any:

    raw = getattr(
        entity,
        "_",
        None,
    )

    if raw is not None:
        return raw

    return entity


def get_entity_attr(
    entity: Any,
    name: str,
) -> Any:

    value = getattr(
        entity,
        name,
        None,
    )

    if value is not None:
        return value

    raw = raw_entity(
        entity
    )

    return getattr(
        raw,
        name,
        None,
    )


def get_entity_type(
    entity: Any,
) -> str:

    value = get_entity_attr(
        entity,
        "type",
    )

    if value is None:

        raw = raw_entity(
            entity
        )

        value = raw.__class__.__name__

    if hasattr(
        value,
        "value",
    ):
        try:
            value = value.value
        except Exception:
            pass

    if hasattr(
        value,
        "name",
    ):
        try:
            value = value.name
        except Exception:
            pass

    return (
        str(
            value or ""
        )
        .lower()
        .replace(
            "-",
            "_",
        )
    )


def get_custom_emoji_id(
    entity: Any,
) -> str | None:

    value = get_entity_attr(
        entity,
        "custom_emoji_id",
    )

    if value is not None:

        value = str(
            value
        )

        if value:
            return value

    value = get_entity_attr(
        entity,
        "document_id",
    )

    if value is not None:

        value = str(
            value
        )

        if value:
            return value

    return None


def is_custom_emoji(
    entity: Any,
) -> bool:

    if get_custom_emoji_id(
        entity
    ):
        return True

    entity_type = get_entity_type(
        entity
    )

    return (
        "custom_emoji" in entity_type
        or "customemoji" in entity_type
        or "messageentitycustomemoji"
        in entity_type
    )


# ============================================================
# UTF-16 HELPERS
# ============================================================

def utf16_width(
    char: str,
) -> int:

    return len(
        char.encode(
            "utf-16-le"
        )
    ) // 2


def build_utf16_map(
    text: str,
) -> dict[int, int]:

    mapping = {
        0: 0
    }

    units = 0

    for index, char in enumerate(
        text
    ):

        units += utf16_width(
            char
        )

        mapping[units] = (
            index + 1
        )

    return mapping


def utf16_to_python_index(
    offset: int,
    mapping: dict[int, int],
) -> int:

    if offset <= 0:
        return 0

    exact = mapping.get(
        offset
    )

    if exact is not None:
        return exact

    candidates = [
        python_index
        for telegram_offset, python_index
        in mapping.items()
        if telegram_offset <= offset
    ]

    if not candidates:
        return 0

    return max(
        candidates
    )


# ============================================================
# TEXT -> CUSTOM EMOJI ID
# ============================================================

def replace_custom_emojis_with_ids(
    message: types.Message,
) -> str | None:

    text, entities, source = get_text_and_entities(
        message
    )

    if not text:
        return None

    mapping = build_utf16_map(
        text
    )

    replacements: list[
        tuple[int, int, str]
    ] = []

    for entity in entities:

        if not is_custom_emoji(
            entity
        ):
            continue

        custom_id = get_custom_emoji_id(
            entity
        )

        if not custom_id:
            continue

        offset = get_entity_attr(
            entity,
            "offset",
        )

        length = get_entity_attr(
            entity,
            "length",
        )

        if offset is None or length is None:
            continue

        start_offset = int(
            offset
        )

        end_offset = (
            start_offset
            + int(length)
        )

        start = utf16_to_python_index(
            start_offset,
            mapping,
        )

        end = utf16_to_python_index(
            end_offset,
            mapping,
        )

        if end <= start:
            continue

        replacements.append(
            (
                start,
                end,
                str(custom_id),
            )
        )

    if not replacements:
        return None

    replacements.sort(
        key=lambda item: (
            item[0],
            item[1],
        ),
        reverse=True,
    )

    result = text

    for start, end, custom_id in replacements:

        result = (
            result[:start]
            + custom_id
            + result[end:]
        )

    LOGGER.info(
        "TEXT CONVERSION | %r -> %r",
        text,
        result,
    )

    return result


# ============================================================
# EXTRACT IDS
# ============================================================

def extract_custom_emoji_ids(
    message: types.Message,
) -> list[str]:

    _, entities, _ = get_text_and_entities(
        message
    )

    found: list[
        tuple[int, int, str]
    ] = []

    for index, entity in enumerate(
        entities,
        start=1,
    ):

        if not is_custom_emoji(
            entity
        ):
            continue

        custom_id = get_custom_emoji_id(
            entity
        )

        if not custom_id:
            continue

        offset = get_entity_attr(
            entity,
            "offset",
        )

        if offset is None:
            offset = 0

        found.append(
            (
                int(offset),
                index,
                str(custom_id),
            )
        )

    found.sort(
        key=lambda item: (
            item[0],
            item[1],
        )
    )

    return [
        custom_id
        for _, _, custom_id
        in found
    ]


# ============================================================
# DEBUG
# ============================================================

def debug_message(
    message: types.Message,
) -> None:

    text, entities, source = get_text_and_entities(
        message
    )

    LOGGER.info(
        "MESSAGE DEBUG | id=%r | source=%s | "
        "text_length=%d | entity_count=%d",
        getattr(
            message,
            "id",
            None,
        ),
        source,
        len(text),
        len(entities),
    )

    LOGGER.info(
        "MESSAGE TEXT | %r",
        text,
    )

    for index, entity in enumerate(
        entities,
        start=1,
    ):

        LOGGER.info(
            "ENTITY #%d | type=%r | offset=%r | "
            "length=%r | custom_emoji_id=%r | "
            "document_id=%r",
            index,
            get_entity_type(entity),
            get_entity_attr(
                entity,
                "offset",
            ),
            get_entity_attr(
                entity,
                "length",
            ),
            get_entity_attr(
                entity,
                "custom_emoji_id",
            ),
            get_entity_attr(
                entity,
                "document_id",
            ),
        )


# ============================================================
# STICKER
# ============================================================

def sticker_info(
    sticker: types.Sticker,
) -> list[str]:

    lines = [
        "<b>🎟 Sticker</b>",
        "",
        "<b>File ID</b>",
        (
            "<code>"
            f"{getattr(sticker, 'file_id', '')}"
            "</code>"
        ),
        "",
        "<b>File Unique ID</b>",
        (
            "<code>"
            f"{getattr(sticker, 'file_unique_id', '')}"
            "</code>"
        ),
    ]

    custom_id = getattr(
        sticker,
        "custom_emoji_id",
        None,
    )

    if custom_id:

        lines.extend(
            [
                "",
                "<b>Custom Emoji ID</b>",
                f"<code>{custom_id}</code>",
            ]
        )

    return lines


# ============================================================
# /START
# ============================================================

async def start_handler(
    client: Client,
    message: types.Message,
) -> None:

    await message.reply_text(
        "<b>🧩 Custom ID Assistant</b>\n\n"
        "<b>/id</b> → Replace custom emojis with IDs.\n"
        "<b>/emojiid</b> → Get custom emoji IDs.\n"
        "<b>/stickerid</b> → Get sticker information.\n"
        "<b>/look</b> → Show IPL button test.",
        disable_web_page_preview=True,
    )


# ============================================================
# /HELP
# ============================================================

async def help_handler(
    client: Client,
    message: types.Message,
) -> None:

    await message.reply_text(
        "<b>Commands</b>\n\n"
        "/id - Extract custom emoji IDs.\n"
        "/emojiid - Extract all custom emoji IDs.\n"
        "/stickerid - Extract sticker IDs.\n"
        "/look - Show the 10 IPL custom-emoji buttons.",
        disable_web_page_preview=True,
    )


# ============================================================
# /LOOK
# ============================================================

async def look_handler(
    client: Client,
    message: types.Message,
) -> None:

    LOGGER.info(
        "/LOOK RECEIVED"
    )

    await send_look_keyboard(
        message
    )


# ============================================================
# /ID
# ============================================================

async def id_handler(
    client: Client,
    message: types.Message,
) -> None:

    LOGGER.info(
        "============================================================"
    )

    LOGGER.info(
        "/ID RECEIVED | command_id=%r",
        getattr(
            message,
            "id",
            None,
        ),
    )

    replied = get_reply_target(
        message
    )

    if replied is None:

        await message.reply_text(
            "Reply to the message containing "
            "your custom emoji(s) and send /id."
        )

        return

    debug_message(
        replied
    )

    converted = replace_custom_emojis_with_ids(
        replied
    )

    if converted is not None:

        await message.reply_text(
            converted,
            parse_mode=None,
            disable_web_page_preview=True,
        )

        return

    sticker = getattr(
        replied,
        "sticker",
        None,
    )

    if sticker is not None:

        await message.reply_text(
            "\n".join(
                sticker_info(
                    sticker
                )
            ),
            disable_web_page_preview=True,
        )

        return

    ids = extract_custom_emoji_ids(
        replied
    )

    if ids:

        await message.reply_text(
            "\n".join(
                f"<code>{emoji_id}</code>"
                for emoji_id in ids
            ),
            disable_web_page_preview=True,
        )

        return

    await message.reply_text(
        "No Telegram custom emoji or sticker "
        "was found in the replied message."
    )


# ============================================================
# /EMOJIID
# ============================================================

async def emojiid_handler(
    client: Client,
    message: types.Message,
) -> None:

    replied = get_reply_target(
        message
    )

    if replied is None:

        await message.reply_text(
            "Reply to a message containing "
            "custom emojis and send /emojiid."
        )

        return

    debug_message(
        replied
    )

    ids = extract_custom_emoji_ids(
        replied
    )

    if not ids:

        await message.reply_text(
            "No Telegram custom emoji was found "
            "in the replied message."
        )

        return

    lines = [
        (
            "<b>✨ Custom Emoji IDs "
            f"({len(ids)})</b>"
        ),
        "",
    ]

    for index, emoji_id in enumerate(
        ids,
        start=1,
    ):

        lines.append(
            (
                f"{index}. "
                f"<code>{emoji_id}</code>"
            )
        )

    await message.reply_text(
        "\n".join(lines),
        disable_web_page_preview=True,
    )


# ============================================================
# /STICKERID
# ============================================================

async def stickerid_handler(
    client: Client,
    message: types.Message,
) -> None:

    replied = get_reply_target(
        message
    )

    if replied is None:

        await message.reply_text(
            "Reply to a sticker and send /stickerid."
        )

        return

    sticker = getattr(
        replied,
        "sticker",
        None,
    )

    if sticker is None:

        await message.reply_text(
            "The replied message does not contain a sticker."
        )

        return

    await message.reply_text(
        "\n".join(
            sticker_info(
                sticker
            )
        ),
        disable_web_page_preview=True,
    )


# ============================================================
# CLIENT
# ============================================================

def create_client(
    api_id: int,
    api_hash: str,
    bot_token: str,
) -> Client:

    global BOT_TOKEN_VALUE

    if not api_id:
        raise RuntimeError(
            "API_ID is missing."
        )

    if not api_hash:
        raise RuntimeError(
            "API_HASH is missing."
        )

    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN is missing."
        )

    BOT_TOKEN_VALUE = str(
        bot_token
    )

    app = Client(
        "custom_id_bot",
        api_id=int(
            api_id
        ),
        api_hash=api_hash,
        bot_token=bot_token,
        in_memory=True,
    )

    app.add_handler(
        MessageHandler(
            start_handler,
            filters.command("start"),
        )
    )

    app.add_handler(
        MessageHandler(
            help_handler,
            filters.command("help"),
        )
    )

    app.add_handler(
        MessageHandler(
            look_handler,
            filters.command("look"),
        )
    )

    app.add_handler(
        MessageHandler(
            id_handler,
            filters.command("id"),
        )
    )

    app.add_handler(
        MessageHandler(
            emojiid_handler,
            filters.command("emojiid"),
        )
    )

    app.add_handler(
        MessageHandler(
            stickerid_handler,
            filters.command("stickerid"),
        )
    )

    # Silent callback handler.
    app.add_handler(
        __import__(
            "pyrogram"
        ).handlers.CallbackQueryHandler(
            look_callback_handler,
            filters.regex(
                r"^look:"
            ),
        )
    )

    LOGGER.info(
        "CLIENT CREATED | Pyrogram client ready"
    )

    LOGGER.info(
        "/LOOK ENABLED | "
        "10 IPL custom emoji buttons configured"
    )

    return app


def main(
    api_id: int,
    api_hash: str,
    bot_token: str,
) -> None:

    LOGGER.info(
        "STARTING CUSTOM ID BOT"
    )

    app = create_client(
        api_id,
        api_hash,
        bot_token,
    )

    app.run()


if __name__ == "__main__":

    LOGGER.info(
        "bot.py executed directly"
    )