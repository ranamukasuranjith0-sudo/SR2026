"""
Telegram bot handlers — routes messages to the Claude agent.
"""
import logging
import os
import tempfile
from pathlib import Path
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from telegram.constants import ChatAction, ParseMode
from bot.agent import chat, reset_history, get_history_length
from config.settings import settings

logger = logging.getLogger(__name__)

SUPPORTED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
}
SUPPORTED_EXTENSIONS = {".pdf", ".xlsx", ".xls"}


def _is_allowed(user_id: int) -> bool:
    return settings.is_allowed(user_id)


async def _send_typing(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id, action=ChatAction.TYPING
    )


async def _reply(update: Update, text: str) -> None:
    try:
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
    except Exception:
        await update.message.reply_text(text)


# ── Commands ──────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not _is_allowed(user.id):
        await update.message.reply_text("⛔ Accès non autorisé.")
        return

    name = settings.assistant_name
    await _reply(update,
        f"👋 Bonjour {user.first_name} ! Je suis **{name}**, votre assistant personnel.\n\n"
        f"Je peux vous aider à :\n"
        f"• 🔍 Faire des recherches web\n"
        f"• 💼 Rédiger et publier des posts LinkedIn\n"
        f"• 📅 Créer des réunions et rendez-vous Google\n"
        f"• 📧 Envoyer des emails personnalisés\n"
        f"• 📄 Traiter des fichiers PDF et Excel → saisie automatique\n"
        f"• 💬 Discuter et vous conseiller\n\n"
        f"Envoyez-moi un fichier PDF ou Excel pour le traiter !\n"
        f"Que puis-je faire pour vous ?"
    )


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update.effective_user.id):
        return
    reset_history(update.effective_user.id)
    await _reply(update, "🔄 Conversation réinitialisée. On repart de zéro !")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update.effective_user.id):
        return
    name = settings.assistant_name
    await _reply(update,
        f"**{name} — Guide rapide**\n\n"
        f"**Commandes :**\n"
        f"`/start` — Message de bienvenue\n"
        f"`/reset` — Effacer l'historique de conversation\n"
        f"`/status` — État de l'assistant\n"
        f"`/extraction` — Voir le fichier Excel de sortie\n"
        f"`/help` — Afficher cette aide\n\n"
        f"**Traitement de documents :**\n"
        f"Envoyez directement un fichier **PDF** ou **Excel** (.xlsx/.xls),\n"
        f"optionnellement accompagné d'une instruction (ex: _«extrais les factures»_).\n"
        f"L'agent extrait les données et les saisit automatiquement dans le fichier de sortie.\n\n"
        f"**Autres exemples :**\n"
        f"• _«Recherche les dernières nouvelles sur l'IA générative»_\n"
        f"• _«Rédige un post LinkedIn sur notre lancement produit»_\n"
        f"• _«Planifie une réunion avec jean@example.com demain à 14h»_\n"
        f"• _«Envoie un email de relance à marie@example.com»_"
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update.effective_user.id):
        return
    user_id = update.effective_user.id
    history_len = get_history_length(user_id)
    await _reply(update,
        f"✅ **Assistant actif**\n"
        f"• Modèle : `{settings.claude_model}`\n"
        f"• Messages en mémoire : `{history_len}`\n"
        f"• Fuseau horaire : `{settings.timezone}`"
    )


async def cmd_extraction(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send the current output Excel file to the user."""
    if not _is_allowed(update.effective_user.id):
        return
    from config.columns import OUTPUT_EXCEL_PATH
    output_path = Path(OUTPUT_EXCEL_PATH)
    if not output_path.exists():
        await _reply(update, "📭 Aucune extraction disponible pour l'instant.")
        return
    await _send_typing(update, context)
    await update.message.reply_document(
        document=output_path.open("rb"),
        filename=output_path.name,
        caption="📊 Voici le fichier Excel d'extraction.",
    )


# ── Document handler ──────────────────────────────────────────────────────────

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle PDF and Excel file uploads, route them through the agent."""
    user = update.effective_user
    if not _is_allowed(user.id):
        await update.message.reply_text("⛔ Accès non autorisé.")
        return

    doc = update.message.document
    if not doc:
        return

    mime = doc.mime_type or ""
    file_name = doc.file_name or ""
    ext = Path(file_name).suffix.lower()

    # Determine type
    if mime in SUPPORTED_MIME_TYPES:
        ext = SUPPORTED_MIME_TYPES[mime]
    elif ext not in SUPPORTED_EXTENSIONS:
        await _reply(update,
            "⚠️ Format non supporté. Envoyez un fichier **PDF** (.pdf) "
            "ou **Excel** (.xlsx / .xls)."
        )
        return

    await _send_typing(update, context)

    # Download to a temp file preserving extension
    tg_file = await doc.get_file()
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp_path = tmp.name

    try:
        await tg_file.download_to_drive(tmp_path)
        logger.info("User %s uploaded %s → %s", user.id, file_name, tmp_path)

        # Optional caption as instruction
        caption = update.message.caption or ""
        doc_type = "PDF" if ext == ".pdf" else "Excel"
        instruction = caption.strip() if caption.strip() else f"Traite ce fichier {doc_type}."

        user_message = (
            f"{instruction}\n\n"
            f"Le fichier {doc_type} a été sauvegardé ici : {tmp_path}\n"
            f"Extrais toutes les informations pertinentes et saisis-les "
            f"dans le fichier Excel de sortie via l'outil write_to_excel."
        )

        reply = await chat(user_id=user.id, user_message=user_message)
    except Exception as e:
        logger.error("Document handling error for user %s: %s", user.id, e)
        reply = "😕 Une erreur s'est produite lors du traitement du fichier."
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    await _reply(update, reply)


# ── Text message handler ──────────────────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not _is_allowed(user.id):
        await update.message.reply_text("⛔ Accès non autorisé.")
        return

    user_text = update.message.text
    if not user_text or not user_text.strip():
        return

    logger.info("User %s: %s", user.id, user_text[:80])
    await _send_typing(update, context)

    try:
        reply = await chat(user_id=user.id, user_message=user_text)
    except Exception as e:
        logger.error("Agent error for user %s: %s", user.id, e)
        reply = "😕 Une erreur inattendue s'est produite. Veuillez réessayer dans quelques instants."

    await _reply(update, reply)


# ── App builder ───────────────────────────────────────────────────────────────

def build_application() -> Application:
    app = Application.builder().token(settings.telegram_bot_token).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("extraction", cmd_extraction))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    return app


async def set_bot_commands(app: Application) -> None:
    await app.bot.set_my_commands([
        BotCommand("start", "Démarrer l'assistant"),
        BotCommand("help", "Aide et exemples"),
        BotCommand("status", "État de l'assistant"),
        BotCommand("extraction", "Télécharger le fichier Excel de sortie"),
        BotCommand("reset", "Effacer la conversation"),
    ])
