import configparser
import re
from collections.abc import Collection

import telebot
from telebot.formatting import escape_markdown
from telebot.types import Message

from handlers import HandlerRegistry
from post_data_sender import PostDataSender
from post_handling_policies import DescriptionPolicy, PostHandlingPolicies, SpoilerPolicy
from post_orchestrator import PostOrchestrator


class TelegramRoutes:
    def __init__(
        self,
        bot: telebot.TeleBot,
        config: configparser.ConfigParser,
        allowed_users: Collection[int] | None,
        allowed_chats: Collection[int],
        bot_id: int,
        handlers_to_process,
        supported_sites_regex: str,
        post_orchestrator: PostOrchestrator,
        *,
        handler_registry: HandlerRegistry,
    ) -> None:
        self.bot = bot
        self.config = config
        self.allowed_users = allowed_users
        self.allowed_chats = allowed_chats
        self.bot_id = bot_id
        self.handlers_to_process = handlers_to_process
        self.supported_sites_regex = supported_sites_regex
        self.post_orchestrator = post_orchestrator
        self.handler_registry = handler_registry

    def _is_allowed_user(self, message: Message) -> bool:
        return (
            self.allowed_users is None
            or (message.from_user is not None and message.from_user.id in self.allowed_users)
            or message.chat.id in self.allowed_chats
        )

    def register_handlers(self) -> None:
        @self.bot.message_handler(commands=['start', 'help'])
        def send_welcome(message: Message) -> None:
            if self._is_allowed_user(message):
                welcome_message_text = escape_markdown("Hi, I can download media from different social media and send" +
                                                       " them to you here on telegram. Send me a link and I'll take care of the rest.")
                self.bot.reply_to(message=message, text=welcome_message_text)
            else:
                print(message.from_user)
                unwelcome_message_text = escape_markdown("Hi, only approved users can use me. Contact " +
                                                         self.config['config']['owner_username'] +
                                                         " if you think you should get the access :)")
                self.bot.reply_to(message=message,
                                  text=unwelcome_message_text,
                                  parse_mode=None)

        @self.bot.message_handler(regexp=self.supported_sites_regex, func=self._is_allowed_user)
        def handle_supported_site(message: Message) -> None:
            if message.forward_origin and message.forward_origin.type == "user" and message.forward_origin.sender_user.id == self.bot_id:
                return

            post_handling_policies = self._parse_post_handling_policies(
                message.text)

            msg_content = message.text.split()

            matched = False
            processed = set()
            for handler in self.handlers_to_process:
                if not self._site_allowed(message, handler.SITE_NAME):
                    continue
                links = self._extract_site_links(
                    msg_content, handler.URL_REGEX)
                for link in links:
                    if handler.SITE_NAME == "peertube" and link in processed:
                        continue
                    matched = True
                    processed.add(link)
                    self.post_orchestrator.process_link_for_handler(
                        message,
                        link,
                        handler,
                        post_handling_policies=post_handling_policies,
                    )

            if not matched:
                self._reply_unsupported_in_private(message)

        @self.bot.message_handler(regexp="http", func=self._is_allowed_user)
        def handle_link(message: Message) -> None:
            self._reply_unsupported_in_private(message)

        @self.bot.message_handler(regexp="test", func=self._is_allowed_user)
        def test(message: Message) -> None:
            pass

    def _reply_unsupported_in_private(self, message: Message) -> None:
        if message.chat.type == "private":
            self.bot.reply_to(message, escape_markdown("This site is not supported yet."))

    def _site_allowed(self, message: Message, site: str) -> bool:
        return self.handler_registry.site_allowed_in_chat(site, message.chat.id, message.chat.type)

    def register_special_derpibooru_handler(self, booru_handler, post_data_sender: PostDataSender) -> None:
        @self.bot.message_handler(regexp=r"^\s*(>>|»)[!?]?\d+\s*", func=self._is_allowed_user)
        def handle_derpibooru_magic_character_request(message: Message) -> None:
            if not self._site_allowed(message, booru_handler.SITE_NAME):
                return
            msg_text = message.text.strip()
            msg_text = msg_text.lstrip(">>").lstrip("»")

            if msg_text.startswith("!"):
                post_data = booru_handler.handle_with_options(
                    "https://derpibooru.org/{}".format(msg_text.lstrip("!")), allow_nsfw=True, spoil_nsfw=False)
            elif msg_text.startswith("?"):
                post_data = booru_handler.handle_with_options(
                    "https://derpibooru.org/{}".format(msg_text.lstrip("?")))
            else:
                post_data = booru_handler.handle_with_options(
                    "https://derpibooru.org/{}".format(msg_text), allow_nsfw=False)

            if post_data is not None:
                post_data_sender.send(message, post_data)
            else:
                print("Can't handle derpibooru img {}".format(msg_text))

    def _parse_post_handling_policies(self, message_text: str) -> PostHandlingPolicies:
        if "BBspoiler=True" in message_text:
            spoiler_policy = SpoilerPolicy.FORCE_SPOILER
        elif "BBspoiler=False" in message_text:
            spoiler_policy = SpoilerPolicy.FORCE_NO_SPOILER
        else:
            spoiler_policy = SpoilerPolicy.KEEP_ORIGINAL

        if "BBnoDesc=True" in message_text:
            description_policy = DescriptionPolicy.REMOVE_DESCRIPTION
        else:
            description_policy = DescriptionPolicy.KEEP_ORIGINAL

        return PostHandlingPolicies(
            spoiler_policy=spoiler_policy,
            description_policy=description_policy,
        )

    def _extract_site_links(self, msg_content: list[str], url_regex: str) -> list[str]:
        r = re.compile(url_regex)
        links = []
        for token in msg_content:
            normalized_token = self._normalize_message_token(token)
            if not normalized_token:
                continue

            if r.match(normalized_token.lower()):
                links.append(normalized_token)

        return links

    def _normalize_message_token(self, token: str) -> str:
        token = token.strip()
        token = token.lstrip("'\"([{<")
        token = token.rstrip(".,!?;:'\"])}>")
        return token
