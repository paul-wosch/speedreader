#!/usr/bin/env python3
# This code is licensed under GNU General Public License v3.0.
import argparse
import logging
import math
import os
import random
import re
import sys
import tkinter as tk
from decimal import DivisionByZero
from pprint import pprint
from subprocess import run
from time import sleep
from tkinter import TclError, font
from typing import Optional

# -----------------------------------------------------------
# LOGGING
# -----------------------------------------------------------
LOG_LEVEL_ON_STARTUP = "INFO"

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s %(levelname)s: %(message)s (%(filename)s:%(funcName)s line %(lineno)d)"
)


def disable_log_to_console():
    """Remove StreamHandler from the root logger."""
    root_logger = logging.getLogger()
    # Remove any StreamHandler
    for handler in root_logger.handlers[:]:
        if isinstance(handler, logging.StreamHandler):
            root_logger.removeHandler(handler)
    logger.info("Logging to console disabled")


def set_log_level(level: str, verbose: bool = True):
    """Set the overall log level for the root logger."""
    # Convert string to logging constant
    numeric_level = getattr(logging, level.upper(), None)
    try:
        if not isinstance(numeric_level, int):
            raise ValueError("Invalid log level: %s" % level)
        # Get the root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(numeric_level)
        # Set the level for all its handlers
        for handler in root_logger.handlers:
            handler.setLevel(numeric_level)
        if verbose:
            logger.info("Log level set to `%s`", level.upper())
    except ValueError as e:
        if verbose:
            logger.error("Failed to set log level: %s", e)


set_log_level(LOG_LEVEL_ON_STARTUP, False)


# -----------------------------------------------------------
# HANDLE OPTIONAL DEPENDENCIES / FEATURES
# -----------------------------------------------------------
class FeatureImports:
    def __init__(self):
        self.has_requests = False
        self.has_beautiful_soup = False
        self.has_web_scraping = False
        self.logger = logging.getLogger(__name__)
        self._load_dependencies()

    def _load_dependencies(self):
        self._load_requests()
        self._load_beautiful_soup()
        self._verify_web_scraping()

    def _load_requests(self):
        try:
            import requests as _requests  # pyright: ignore [reportMissingModuleSource]

            self.requests = _requests
            self.has_requests = True
            logger.debug("Successfuly imported requests")
        except (ImportError, ModuleNotFoundError) as e:
            logger.warning("Failed to import requests: %s", e)

    def _load_beautiful_soup(self):
        try:
            from bs4 import (  # pyright: ignore [reportMissingImports]
                BeautifulSoup as _BeautifulSoup,
            )

            self.beautiful_soup = _BeautifulSoup
            self.has_beautiful_soup = True
            logger.debug("Successfuly imported Beautiful Soup")
        except (ImportError, ModuleNotFoundError) as e:
            logger.warning("Failed to import Beautiful Soup: %s", e)

    def _verify_web_scraping(self):
        if all([self.has_requests, self.has_beautiful_soup]):
            self.has_web_scraping = True
            logger.info("Web scraping enabled")
        else:
            logger.warning("Web scraping disabled due to import errors")


# -----------------------------------------------------------
# CONFIGURATION AND CLI ARGUMENT PARSING
# -----------------------------------------------------------
class Config:
    def __init__(self):
        # Explicit defaults to allow invalid user provided values
        self.text_default: str = ""
        self.speed_default: int | float = 360
        self.wpl_default: int = 1
        self.cpl_default: int = 30
        self.timer_default: int = 3
        self.font_size_default: int = 42
        self.position_default: str = "0+0"
        self.mark_calibration_default: int = 0
        self.mark_symbol_default: str = "|"
        self.mark_color_default: int = 37  # light gray
        self.orp_char_color_default: int = 31  # red
        self.log_level_default: str = "WARNING"
        self.write_delay_plot_default: bool = False
        # CLI configurable settings
        self.speed: int | float = self.speed_default
        self.file: str | None = None
        self.url: str | None = None
        self.wpl: int = self.wpl_default
        self.cpl: int = self.cpl_default
        self.timer: int = self.timer_default
        self.use_gui: bool = True
        self.font_size: int = self.font_size_default
        self.position: str = self.position_default
        self.adaptive: bool = True
        self.recalculate_speed = False
        self.log_level: str = self.log_level_default
        self.write_delay_plot: bool = self.write_delay_plot_default
        # Additional constants from config.py
        self.mark_calibration: int = self.mark_calibration_default
        self.mark_symbol: str = self.mark_symbol_default
        self.mark_color: int = self.mark_color_default
        self.orp_char_color: int = self.orp_char_color_default
        # Enhanced delay settings
        self.delay_on_stop = True  # Additional delay for stop and punctuation chars
        self.delay_factor = 1.618 if self.delay_on_stop else 1
        self.base_delay: int | float = 0
        self.base_length: int = 4
        self.increase_factor: float = 1.8
        self.decrease_factor: float = 0.8
        self.alpha: float = 0.3785
        self.max_factor: int | float = 5
        self.k: float = 0.03
        # Text processing
        self.text = self.text_default
        self.punctuation_chars = (",", ";", ":")
        self.stop_chars = (".", "?", "!")
        # Update defaults from config
        # Optionally use CLI arguments to override user configuration
        self.load_settings()
        self.update_cfg_from_settings()
        # Initialize logger instance
        self.logger = logging.getLogger(__name__)

    def load_settings(self):
        try:
            # /home/{USERNAME}/.config/speedreader/config.py
            # path = f'/home/{os.getlogin()}/.config/speedreader/config.py'
            # sys.path.insert(0, path)
            # from config import *
            import config

            self._user_config = config  # Store the module
            logger.debug("Successfully imported user settings")
        except (ImportError, ModuleNotFoundError) as e:
            logger.warning("Failed to import user settings: %s; using defaults", e)

    def update_cfg_from_settings(self, filename=None):
        """Update defaults w/ user configuration from config.py."""
        if not hasattr(self, "_user_config"):
            return
        attributes: dict[str, tuple[str, type]] = {
            "TXT": ("txt", str),
            "SPEED": ("speed", int),
            "WPL": ("wpl", int),
            "CPL": ("cpl", int),
            "TIMER": ("timer", int),
            "FONT_SIZE": ("font_size", int),
            "MARK_CALIBRATION": ("mark_calibration", int),
            "MARK_SYMBOL": ("mark_symbol", str),
            "MARK_COLOR": ("mark_color", int),
            "ORP_CHAR_COLOR": ("orp_char_color", int),
            "LOG_LEVEL": ("log_level", str),
        }
        for key, value in attributes.items():
            logger.debug("Trying to update %s from user settings", value[0])
            self._update_single_attribute_from_settings({key: value})

    def _update_single_attribute_from_settings(
        self, attribute: dict[str, tuple[str, type]]
    ):
        """Update a single default w/ user configuration from config.py."""
        attr_import = next(iter(attribute))
        attr_update, attr_type = next(iter(attribute.values()))
        config = self._user_config
        if hasattr(config, attr_import) and isinstance(
            getattr(config, attr_import), attr_type
        ):
            key = attr_update
            value = getattr(config, attr_import)
            setattr(self, key, value)
            logger.debug(
                "Updated %s from user settings: %s = %s",
                attr_update,
                attr_import,
                value,
            )
        else:
            logger.warning(
                "Failed to update %s from user settings: %s", attr_update, attr_import
            )

    def update(self, cfg: dict | None = None, **kwargs):
        """Update the configuration from dict or keyword arguments."""
        cfg = cfg or {}
        # Merge dict and **kwargs, with **kwargs taking precedence
        updates = {**cfg, **kwargs}
        for key, value in updates.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def get(self):
        """Return a dictionary containing attributes as key value pairs."""
        return {
            "speed": self.speed,
            "file": self.file,
            "wpl": self.wpl,
            "cpl": self.cpl,
            "url": self.url,
            "timer": self.timer,
            "use_gui": self.use_gui,
            "font_size": self.font_size,
            "position": self.position,
            "adaptive": self.adaptive,
            "recalculate_speed": self.recalculate_speed,
            "punctuation_chars": self.punctuation_chars,
            "stop_chars": self.stop_chars,
            "log_level": self.log_level,
            "write_delay_plot": self.write_delay_plot,
        }


class ArgumentParser:
    def __init__(self, cfg: Config):
        # Inject configuaration
        self.cfg = cfg
        # Define argparse help texts
        self.file_help_text = "provide a text file as source"
        self.speed_help_text = "set the speed in words per minute"
        self.wpl_help_text = "set max number of words per line"
        self.cpl_help_text = "set max characters per lines"
        self.timer_help_text = "show countdown timer for n seconds"
        self.url_help_text = "use url to scrape text from a website as source"
        self.gui_help_text = "use experimental Tkinter GUI"
        self.size_help_text = "set the GUI font size"
        self.position_help_text = (
            "Adjust GUI window position ('h+v'; negative values allowed)"
        )
        self.adaptive_help_text = "Enable dynamic delay based on word length instead of static 4 / 8 / 20 char thresholds"
        self.recalculate_help_text = "Compensate for average effective speed difference"
        self.debug_help_text = "Show a debug message"
        self.log_level_help_text = "Set the log level"
        self.write_plot_help_text = "Write a delay plot to csv file for adaptive delay analysis. (GUI mode only)"
        # Build argparse instance
        self.parser = self.build()
        # Update configuration state
        self.update_cfg()

    def update_cfg(self):
        """Update configuration w/ cli arguments."""
        self.cfg.update(self.getargs())

    def build(self):
        """Create arg parser instance w/ optional and positional args."""
        parser = argparse.ArgumentParser(
            formatter_class=argparse.ArgumentDefaultsHelpFormatter
        )
        parser.suggest_on_error = True

        # Use groups to enforce exlusivity between optional args and optional and positional args
        source_grp = parser.add_mutually_exclusive_group()
        source_grp.add_argument(
            "-f",
            "--file",
            dest="file_opt",
            metavar="PATH",
            type=str,
            help=self.file_help_text,
        )
        source_grp.add_argument(
            "-u",
            "--url",
            dest="url_opt",
            metavar="URL",
            type=str,
            help=self.url_help_text,
        )

        speed_grp = parser.add_mutually_exclusive_group()
        speed_grp.add_argument(
            "-s",
            "--speed",
            dest="speed_opt",
            metavar="WPM",
            type=int,
            default=self.cfg.speed_default,
            help=self.speed_help_text,
        )

        parser.add_argument(
            "-w",
            "--wpl",
            dest="wpl_opt",
            metavar="WPL",
            type=int,
            default=self.cfg.wpl_default,
            help=self.wpl_help_text,
        )
        parser.add_argument(
            "-c",
            "--cpl",
            dest="cpl_opt",
            metavar="CPL",
            type=int,
            default=self.cfg.cpl_default,
            help=self.cpl_help_text,
        )

        timer_grp = parser.add_mutually_exclusive_group()
        timer_grp.add_argument(
            "-t",
            "--timer",
            dest="timer_opt",
            metavar="TIMER",
            type=int,
            default=self.cfg.timer_default,
            help=self.timer_help_text,
        )

        parser.add_argument("-g", "--gui", action="store_true", help=self.gui_help_text)
        parser.add_argument(
            "-z",
            "--size",
            type=int,
            default=self.cfg.font_size_default,
            help=self.size_help_text,
        )
        parser.add_argument(
            "-a", "--adaptive", action="store_true", help=self.adaptive_help_text
        )
        parser.add_argument(
            "-r", "--recalculate", action="store_true", help=self.recalculate_help_text
        )
        parser.add_argument(
            "-p",
            "--position",
            metavar="POS",
            nargs=1,
            type=str,
            default=self.cfg.position_default,
            help=self.position_help_text,
        )

        parser.add_argument(
            "-d", "--debug", action="store_true", help=self.debug_help_text
        )
        parser.add_argument(
            "-l",
            "--loglevel",
            choices=["DEBUG", "INFO", "WARNING", "CRITICAL"],
            type=str,
            default=self.cfg.log_level,
            help=self.log_level_help_text,
        )
        parser.add_argument(
            "--plot", action="store_true", help=self.write_plot_help_text
        )

        # allow a small set of optional positional arguments
        source_grp.add_argument(
            "file_pos", metavar="PATH", nargs="?", type=str, help=self.file_help_text
        )
        speed_grp.add_argument(
            "speed_pos", metavar="WPM", nargs="?", type=int, help=self.speed_help_text
        )
        timer_grp.add_argument(
            "timer_pos", metavar="TIMER", nargs="?", type=int, help=self.timer_help_text
        )

        return parser

    def getargs(self) -> dict[str, int | float | str | None]:
        """Parse and return the provided command line arguments."""
        args = self.parser.parse_args()

        # normalize optional / positional args
        speed = args.speed_pos if args.speed_pos is not None else args.speed_opt
        file = args.file_pos if args.file_pos is not None else args.file_opt
        timer = args.timer_pos if args.timer_pos is not None else args.timer_opt

        if args.debug:
            print("speed:", speed, "file:", file, "timer:", timer)
            pprint(args)
            raise SystemExit()

        return {
            "speed": speed,
            "file": file,
            "wpl": args.wpl_opt,
            "cpl": args.cpl_opt,
            "url": args.url_opt,
            "timer": timer,
            "use_gui": args.gui,
            "font_size": args.size,
            "position": args.position[0],
            "adaptive": args.adaptive,
            "recalculate_speed": args.recalculate,
            "log_level": args.loglevel,
            "write_delay_plot": args.plot,
        }


# -----------------------------------------------------------
# TEXT INPUT RETRIEVAL AND PROCESSING
# -----------------------------------------------------------
def load_website(features: FeatureImports, url: str | None = None):
    """Return main text from a website given its url."""
    url = "" if url is None else url
    # TODO: consider using Trafilatura for webscraping (https://github.com/adbar/trafilatura)
    if features.has_web_scraping:
        requests = features.requests
        beautiful_soup = features.beautiful_soup
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
        ]
        headers = {"User-Agent": random.choice(user_agents)}
        clean_text = None
        try:
            response = requests.get(url, headers=headers)
            soup = beautiful_soup(response.text, "html.parser")

            # Remove script and style elements
            for script_or_style in soup(["script", "style"]):
                script_or_style.extract()

            # Try to fetch the main element only
            main_element = soup.find("main")
            if not main_element:
                main_element = soup

            # Get text and clean up whitespace
            text = main_element.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            clean_text = "\n".join(chunk for chunk in chunks if chunk)
        except requests.exceptions as e:
            logging.error("Failed retrieve %s: %s", url, e)
        except AttributeError as e:
            logging.error("Failed to scrape %s: %s", url, e)
        return clean_text


def load_textfile(filename: str):
    """Return text from a text file."""
    try:
        with open(filename, mode="r", encoding="utf-8") as file:
            text = file.read()
    except (FileNotFoundError, PermissionError, OSError) as e:
        logging.error("Failed to process '%s': %s", filename, e)
        text = None
    return text


def get_text(features: FeatureImports, url=None, filename=None) -> str:
    text = None
    if url is not None:
        text = load_website(features, url)
    elif filename and not text:
        text = load_textfile(filename=filename)
    return text if text else cfg.text_default


class TextPreprocessor:
    """
    Your current `__init__` is empty because the class has no internal state. You would need a full `__init__` method for cases like:

    1.  **Configuration**: To pass in options, such as a list of custom stopwords to remove or a flag to enable/disable certain cleaning steps.
        ```python
        def __init__(self, remove_numbers=True, custom_stopwords=None):
            self.remove_numbers = remove_numbers
            self.custom_stopwords = custom_stopwords or []
        ```
    2.  **Stateful Data**: To pre-load data that will be used by the methods, like a compiled regex pattern or a dictionary of contractions.
        ```python
        def __init__(self):
            self.contractions = {"don't": "do not", "can't": "cannot"}
            self.word_pattern = re.compile(r'\\w+')
        ```
    3.  **Dependency Injection**: To inject external dependencies, such as a specific logger or a custom tokenizer function.
        ```python
        def __init__(self, logger):
            self.logger = logger
        ```

    In these cases, `__init__` sets up the instance's attributes, making the object ready for use with its specific configuration.

    It would be better to split the clean method into several smaller methods as the number of normalization steps increases.
    The main clean method would then orchestrate the process:
        ```python`
        def clean(self, text):
            text = self._remove_punctuation(text)
            text = self._remove_numbers(text)
            text = self._normalize_whitespace(text)
            return text
        ```

    To use your class from within a module, you need to create an instance of the class and then call its methods.

    # Create an instance of the TextPreprocessor class
    preprocessor = TextPreprocessor()

    # Apply the text processing methods
    cleaned_text = preprocessor.clean("Hello, World! 123")
    words = preprocessor.chunk(cleaned_text)

    print(words)  # Output: ['Hello', 'World']

    This is the standard and most straightforward approach. The instance (preprocessor) holds the state and provides access to the clean and chunk methods.
    """

    def __init__(self):
        pass

    def clean(self, text):
        # Convert unicode to ASCII
        # text = unidecode.unidecode(text)

        # Remove punctuation and non-alphanumeric characters (except spaces)
        text = re.sub(r"[^\w\s]", " ", text)

        # Remove numbers
        text = re.sub(r"[0-9]+", "", text)

        # Normalize whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def normalize_quotation_marks(self, text):
        """Replace any type of quotation mark with its » or « couter part."""
        pass

    def normalize_coumpound_words(self, text):
        """Normalize compound words (hyphenated compounds).

        Pattern: (.)[-](.)
        Substitution: \1 · \2
        Example: "Fine-tuning and zero-shot learning" -> Fine · tuning and zero · shot learning
        """
        import re

        return re.sub(r"(.)[-](.)", r"\1 · \2", text)

    def chunk(self, text):
        # Split into words for RSVP display
        return text.split()

    # TODO: include an option to split words on additional chars like hyphens
    """
    # Alternative split function using regexp
    # Disabled as it needs debugging
    def split_words(text, separators=[" ", "-"]):
        # regexp = f'''r'[{"".join(separators)}]''''
        # return re.split(regexp, text)
        return re.split(r"[ -]+", text)
    """


# -----------------------------------------------------------
# DELAY PROCESSING
# -----------------------------------------------------------
class DelayProcessor:
    def __init__(
        self,
        cfg: Config,
        words: list[str] = [],
    ):
        # Inject configuaration to keep Config the single source of truth
        self.cfg = cfg
        self.words = []
        # Initialize logger instance
        self.logger = logging.getLogger(__name__)

    def safe_update(self, cfg: dict | None = None, **kwargs):
        """Update configuration from dict or keyword arguments w/ speed sanitization."""
        self.cfg.update(cfg, **kwargs)
        self.cfg.speed = self.sanitize_speed()

    def set_speed(self, wpm: int | float):
        """Update speed to the given value."""
        self.cfg.speed = wpm

    def set_base_delay(self, delay: int | float | None = None):
        """Set the base delay to the given delay.

        Derive base delay from current speed if delay is omitted.
        """
        if delay is None:
            delay = self.convert_speed_to_delay(self.cfg.speed)
        self.cfg.base_delay = delay

    def sanitize_speed(self, speed: int | float | None = None) -> int | float:
        if speed is None:
            speed = self.cfg.speed
        return speed if speed >= 25 else 25

    def convert_speed_to_delay(self, speed: int | float | None = None) -> float:
        """Return delay for the the given speed (words per minute)."""
        if speed is None:
            speed = self.cfg.speed
        speed = self.sanitize_speed(speed)
        if self.cfg.use_gui:
            return 60 / speed * 1000
        return 60 / speed

    def convert_delay_to_speed(self, delay: int | float | None = None) -> float:
        """Return speed in words per minute for the given delay."""
        self.logger.debug("Entering delay to speed conversion (delay: %s)", delay)
        if delay is None:
            delay = self.cfg.base_delay
        try:
            speed = 60 * 1000 / delay if self.cfg.use_gui else 60 / delay
        except DivisionByZero:
            logging.error(
                "Delay to speed conversion failed: Delay must be greater than 0"
            )
            speed = self.cfg.speed
        sanitized = self.sanitize_speed(speed)
        self.logger.debug(
            "Delay: %s, Speed: %s, Sanitized Speed: %s", delay, speed, sanitized
        )
        return sanitized

    def get_compensated_delay(self, words: list[str]):
        """Return a compensated base delay using average effective speed for the given text."""
        self.logger.debug("Entering delay compensation (words: %s)", len(words))
        effective_speed = self.get_effective_speed(words)
        self.logger.debug("Effective Speed: %s", effective_speed)
        compensated_speed = self.cfg.speed / effective_speed * self.cfg.speed
        self.logger.debug("Compensated Speed: %s", compensated_speed)
        compensated_delay = self.convert_speed_to_delay(compensated_speed)
        self.logger.debug("Compensated delay: %s", compensated_delay)
        return compensated_delay

    def get_adaptive_delay(self, line_length):
        """Calculate a delay that increases logarithmically with word length.

        Why linear/log can still look linear:

        A plain natural log or a linear multiplier can appear linear over the
        small integer range of typical word lengths;

        what you want is sublinear growth (growth that slows as length increases)
        or an explicit saturation so very long words don’t keep increasing
        delay proportionally.

        Empirical reading-time work often finds non‑linear (log or sublinear)
        relationships between predictability/word properties and processing time.

        "Large-scale evidence for logarithmic effects of word predictability on reading time"
        Cory Shain et al. | Proc Natl Acad Sci U S A. 2024 Feb 29
        https://pmc.ncbi.nlm.nih.gov/articles/PMC10927576/

        "Language Models Explain Word Reading Times Better Than Empirical Predictability"
        Markus J. Hofmann et al. | Front. Artif. Intell., 02 February 2022
        https://doi.org/10.3389/frai.2021.730570

        ===============================
        = Two simple, robust formulas =

        1)  **Sublinear power law (recommended)**

            `f(L) = (L / L₀) ^ α`

            Choose `L₀ = 4`. To make `f(8) = 1.3`:
            `α = log(1.3) / log(2) ≈ 0.3785`

            Delay = base_delay * f(L). This compresses increases (doubling length multiplies delay by 2^α), needs no global max, and is easy to tune.

        2)  **Saturating transform (sigmoid/exponential cap)**

            `f(L) = 1 + (M - 1) * (1 - e^(-k * (L - L₀)))`

            Here `M` is the maximum multiplier (cap), `k` controls how fast you approach the cap. This gives an explicit ceiling for very long words.

        ===============================
        = Tuning advice and tradeoffs =

        If you want 8→1.3 exactly, use the power-law 𝛼 computed above. If you want
        a hard cap (so monstrous tokens don’t blow up delay), use the saturating
        version and set max_factor.

        Short words: treat 𝐿 < 𝐿 0 separately (e.g., multiply by 0.8) or
        use the same formula with a different exponent to avoid too-small delays.

        Perceptual realism: combine length with frequency/predictability
        if you have that data; reading-time literature supports non-linear
        effects of predictability on time.

        ========================
        = Final recommendation =
        Start with the power-law approach (simple, parameter-light).
        If you later see very long tokens causing poor UX, switch to the
        saturating variant or mix both (power-law inside a cap).
        Both approaches do not require knowing the longest word
        in advance and give the diminishing, non-linear growth you want.
        """
        base_delay = self.cfg.base_delay
        base_length = self.cfg.base_length

        # Example: with base_delay=0.2s, delay_powerlaw(8, 0.2) → 0.2 × 1.3 (approx)
        # because we set 𝛼 to match that point.
        def delay_powerlaw(line_length) -> float:
            base_delay = self.cfg.base_delay
            base_length = self.cfg.base_length
            alpha = self.cfg.alpha
            ratio = max(line_length / base_length, 0.1)
            return base_delay * (ratio**alpha)

        def delay_saturating(line_length) -> float:
            base_delay = self.cfg.base_delay
            base_length = self.cfg.base_length
            max_factor = self.cfg.max_factor
            k = self.cfg.k
            if line_length <= base_length:
                return base_delay * 0.8
            factor = 1 + (max_factor - 1) * (
                1 - math.exp(-k * (line_length - base_length))
            )
            return base_delay * factor

        def combined_delay(line_length, short_word_factor=0.8) -> float:
            base_delay = self.cfg.base_delay
            base_length = self.cfg.base_length
            alpha = self.cfg.alpha
            max_factor = self.cfg.max_factor
            k = self.cfg.k
            L = max(1, int(line_length))
            L0 = base_length

            if L <= L0:
                return base_delay * short_word_factor

            ratio = L / L0
            power = ratio**alpha  # P(L)
            saturator = 1 - math.exp(-k * (L - L0))
            mult = 1 + (power - 1) * saturator
            mult = min(mult, max_factor)
            return base_delay * mult

        if line_length == base_length:
            adaptive_delay = base_delay
        elif line_length < base_length:
            adaptive_delay = base_delay * 0.8
        else:
            adaptive_delay = delay_saturating(line_length)

        return adaptive_delay

    def get_static_delay(self, line_length):
        base_delay = self.cfg.base_delay
        short_word_delay = (base_delay * 0.8) - base_delay if line_length < 4 else 0
        long_word_delay = (
            (base_delay * 1.3) - base_delay
            if line_length > 8 and line_length <= 20
            else 0
        )
        very_long_word_delay = (
            (base_delay * 1.6) - base_delay if line_length > 20 else 0
        )
        return int(
            base_delay + long_word_delay + very_long_word_delay + short_word_delay
        )

    def get_effective_delay(self, word) -> float:
        """Adjust display delay to maintain flow and allow natural pauses.

        Static thresholds:
         - 20% - 30% more time to long words (8+ characters)
         - 45 % - 60% more for very long words (20+ characters)
         - 20% less time to short words (under 4 characters)
         - 1.5× base time for words ending in ',', ':', or ';'
         - 2.0× base time for those ending in '.', '?', or '!'

        Adaptive mode:
          - Uses logarithmic delay calculation
          - Ensures smooth, increasing delays for longer words
          - Applies a logarithmic scale to the decrease for short words
          - Avoids hard thresholds, creating a natural flow
          - Is tunable via base_length, increase_factor, and decrease_factor
        """
        base_delay = self.cfg.base_delay
        delay_factor = self.cfg.delay_factor
        adaptive = self.cfg.adaptive
        line_length = len(word)
        delay = (
            self.get_adaptive_delay(line_length)
            if adaptive
            else self.get_static_delay(line_length)
        )
        punctuation_char_delay = (
            (base_delay * delay_factor) - base_delay
            if word.endswith(self.cfg.punctuation_chars)
            else 0
        )
        stop_char_delay = (
            (base_delay * delay_factor * delay_factor) - base_delay
            if word.endswith(self.cfg.stop_chars)
            else 0
        )
        # return int(delay + punctuation_char_delay + stop_char_delay)
        return delay + punctuation_char_delay + stop_char_delay

    def get_effective_speed(self, words) -> float:
        self.logger.debug("Getting effective speed (words: %s)", len(words))
        delays = []
        for word in words:
            delay = self.get_effective_delay(word)
            delays.append(delay)
        avg_delay = sum(delays) / len(delays)
        self.logger.debug(
            "Sum delays: %s Items: %s Avg delay: %s",
            sum(delays),
            len(delays),
            avg_delay,
        )
        self.logger.debug("Estimated effective speed: %s", 60 / 0.1)
        effective_speed = self.convert_delay_to_speed(avg_delay)
        self.logger.debug("Effective speed: %s", effective_speed)
        return effective_speed


# -----------------------------------------------------------
# SHARED HELPERS FOR GUI & CLI
# -----------------------------------------------------------
class SharedHelpers:
    def __init__(self):
        pass

    def get_mid_index(self, line: str) -> int:
        """Return the mid character index for the line."""
        return len(line) // 2

    def get_orp_index(self, mid_index: int) -> int:
        """Return the ORP index for a given index.

        Optimal Recognition Point (ORP):
            Research indicates this point is typically located
            slightly left of the center (approximately 30–40%
            into the word), allowing the brain to process the
            entire word in milliseconds.
        """
        return mid_index + mid_index // -3


# -----------------------------------------------------------
# SPEEDREADER GUI
# -----------------------------------------------------------
class SpeedreaderGUI:
    def __init__(self, delay_processor: DelayProcessor):
        # Inject delay processor, config & shared helpers
        self.delay_processor: DelayProcessor = delay_processor
        self.cfg: Config = self.delay_processor.cfg
        self.shared_helpers = SharedHelpers()
        # Config derived attributes
        self.font_size: int = self.cfg.font_size
        self.position: str = self.cfg.position
        # GUI window dimensons
        self.relative_width: int = 600
        self.relative_height: int = 300
        self.actual_width: int = self.get_actual_width()
        self.actual_height: int = self.get_actual_height()
        self.dimensions: str = self.get_dimensions()
        # Additional GUI attributes
        self.main_window: Optional[tk.Tk] = None
        self.gui_font: Optional[font.Font] = None
        self.main_title: str = "Speedreader"
        self.font_family: str = (
            "Menlo"  # inspect all available fonts w/ `print(font.families())`
        )
        self.font_cfg: dict = {"family": self.font_family, "size": self.font_size}
        # Runtime state (e.g. used by the status bar and page renderer)
        self.is_paused: bool = False
        self.seek: int = 0  # Set the steps used by (fast) forward and rewind
        self.index: int | None = None  # Set the curent index for the wordlist
        self.status_speed: Optional[tk.Label] = None
        self.status_delay: Optional[tk.Label] = None
        self.status_index: Optional[tk.Label] = None  # Add additional labels as needed
        self.text: str = ""  # The complete text to process
        self.line: str = ""  # The current line of text (word or word group)
        self.text_l: Optional[tk.Label] = None  # Label for chars before ORP
        self.text_m: Optional[tk.Label] = None  # Label for ORP char
        self.text_r: Optional[tk.Label] = None  # Label for chars after ORP
        self.effective_delay: int | float | None = None
        self.delay_plot: set = set()  # used to observe different delay modes
        # Create logger instance
        self.logger = logging.getLogger(__name__)

    # -------------------------------------------------------
    # GUI Initialization
    # -------------------------------------------------------
    def get_actual_width(self) -> int:
        """Return the main windows actual width aligned to font size."""
        # TODO: refine resize formula to compensate width by a greater factor
        return int(self.relative_width * (self.font_size / 100 + 1))

    def get_actual_height(self) -> int:
        """Return the main windows actual height aligned to font size."""
        return int(self.relative_height * (self.font_size / 100 + 1))

    def get_dimensions(self) -> str:
        """Get a tktinter dimensions string for setting the geometry property."""
        return str(self.actual_width) + "x" + str(self.actual_height)

    def set_font(self):
        """Configure font settings."""
        self.gui_font = font.Font(**self.font_cfg)

    # -------------------------------------------------------
    # Build main window and sub frames
    # -------------------------------------------------------
    def on_closing(self):
        """Ensure Python process terminates completely when the Tkinter main window is closed."""
        if self.main_window is not None:
            self.main_window.destroy()  # Close the Tkinter window
        sys.exit()  # Terminate the Python process

    def build_main_window(self) -> tk.Tk:
        """Create and return the main window object for the GUI."""
        self.main_window = tk.Tk()
        self.main_window.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.main_window.title(self.main_title)
        self.gui_font = font.Font(**self.font_cfg)
        # Resize and position the main window
        try:
            self.main_window.geometry(self.dimensions + "+" + self.position)
        except TclError:
            # Fallback if position is invalid
            self.main_window.geometry(self.dimensions)
        return self.main_window

    def build_main_frame(self) -> tk.Frame:
        """Create and return a tkinter frame for the main content."""
        # Create a container frame
        main_frame = tk.Frame(
            self.main_window, width=self.actual_width, height=self.actual_height - 100
        )
        # Narrow type from Optional[Font] to Font
        assert self.gui_font is not None
        # Add labels to the frame
        mark_top = tk.Label(main_frame, text="|", font=self.gui_font, fg="dim gray")
        self.text_l = tk.Label(
            main_frame,
            text="",
            font=self.gui_font,
            padx=0,
            pady=0,
            bd=0,
            highlightthickness=0,
            width=20,
            anchor="e",
        )
        self.text_m = tk.Label(
            main_frame,
            text="",
            font=self.gui_font,
            padx=0,
            pady=0,
            bd=0,
            highlightthickness=0,
            width=1,
            fg="red",
        )
        self.text_r = tk.Label(
            main_frame,
            text="",
            font=self.gui_font,
            padx=0,
            pady=0,
            bd=0,
            highlightthickness=0,
            width=20,
            anchor="w",
        )
        mark_bottom = tk.Label(main_frame, text="|", font=self.gui_font, fg="dim gray")

        # Position labels within the frame using grid
        mark_top.grid(row=0, column=1, padx=0)
        self.text_l.grid(row=1, column=0, padx=0)
        self.text_m.grid(row=1, column=1, padx=0)
        self.text_r.grid(row=1, column=2, padx=0)
        mark_bottom.grid(row=2, column=1, padx=0)

        # Pack the frame in the center of the root window
        main_frame.pack_propagate(False)  # prevents resizing to children
        main_frame.place(relx=0.5, rely=0.5, anchor="center")

        return main_frame

    def build_status_frame(self) -> tk.Frame:
        """Create and return a tkinter frame for the status bar."""
        # Create a container frame
        status_frame = tk.Frame(self.main_window, width=self.actual_width)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # Add a Label to the Frame for the status text
        self.status_speed = tk.Label(
            status_frame, text="", fg="gray", anchor="w", width=10
        )
        self.status_delay = tk.Label(
            status_frame, text="", fg="gray", anchor="w", width=10
        )
        self.status_index = tk.Label(
            status_frame, text="", fg="gray", anchor="w", width=10
        )

        # Position labels within the frame using grid
        self.status_speed.grid(row=0, column=0, padx=0, sticky=tk.W)
        self.status_delay.grid(row=0, column=1, padx=0, sticky=tk.W)
        self.status_index.grid(row=0, column=2, padx=0, sticky=tk.E)

        # Configure the grid columns for proper spacing
        status_frame.grid_columnconfigure(0, weight=0)
        status_frame.grid_columnconfigure(1, weight=1)
        status_frame.grid_columnconfigure(2, weight=2)

        return status_frame

    # -------------------------------------------------------
    # Helpers (Status bar, label bulder for line)
    # -------------------------------------------------------
    def toggle_status(self):
        """Disable / enable the status bar."""
        pass

    def update_status(self):
        """Update status bar values."""
        assert (
            self.status_speed is not None
            and self.status_delay is not None
            and self.status_index is not None
        )
        self.status_speed["text"] = f"Speed: {delay_processor.cfg.speed:.0f}"
        self.status_delay["text"] = f"Delay: {delay_processor.cfg.base_delay:.0f}"
        self.status_index["text"] = f"Index: {self.index}"

    def update_line(self, orp_index: int):
        """Update line text labels w/ its left, mid and right part."""
        assert (
            self.text_l is not None
            and self.text_m is not None
            and self.text_r is not None
        )
        self.text_l.config(text=self.line[:orp_index])
        self.text_m.config(text=self.line[orp_index])
        self.text_r.config(text=self.line[orp_index + 1 :])

    def reset_line(self):
        """Remove all text from the line labels."""
        assert (
            self.text_l is not None
            and self.text_m is not None
            and self.text_r is not None
        )
        self.text_l.config(text="")
        self.text_m.config(text="")
        self.text_r.config(text="")

    # -------------------------------------------------------
    # Runtime helpers
    # -------------------------------------------------------
    def change_speed(self, value: int):
        """Change the speed by the given value (Decrement w/ negative values)."""
        updated_speed = delay_processor.convert_delay_to_speed() + value
        updated_delay = delay_processor.convert_speed_to_delay(updated_speed)
        delay_processor.safe_update(speed=updated_speed, base_delay=updated_delay)
        self.update_status()

    def toggle_pause(self, event):
        """Toggle the pause state."""
        self.is_paused = not self.is_paused

    def set_seek(self, steps: int = 0):
        """Set the steps for forward and rewind actions."""
        self.seek = steps

    def set_index(self, index: int = 0):
        """Set index to the given value."""
        self.index = index

    def fast_fw_rw(self, index: int) -> int:
        """Reposition and return the index for (fast) forward or rewind."""
        if index + self.seek >= 0 and index + self.seek <= len(self.text):
            index += self.seek
        elif index + self.seek < 0:
            index = 0
        else:
            index = len(self.text) - 1
        self.set_seek(0)
        self.update_status()
        return index

    # -------------------------------------------------------
    # Delay observability and tracing
    # -------------------------------------------------------
    def qualifies_for_delay_plot(self) -> bool:
        conditions = [
            not self.line.endswith(self.cfg.stop_chars),
            not self.line.endswith(self.cfg.punctuation_chars),
        ]
        return all(conditions)

    def update_delay_plot(self):
        """Add word lengths with corresponding delay to delay plot data set."""
        if self.qualifies_for_delay_plot():
            self.delay_plot.add((len(self.line), self.effective_delay))

    def convert_delay_plot_to_list(self) -> list[tuple[str, str]]:
        """Return a list of tuples for the delay plot data set."""
        delay_plot_data = [("length", "delay")]
        for length, delay in self.delay_plot:
            delay_plot_data.append((str(length), str(delay)))
        return delay_plot_data

    def write_plot_to_csv(self):
        """Write a csv file with delay and word length data pairs.""" ""
        data = self.convert_delay_plot_to_list()
        filename = "delayplot.csv"
        try:
            with open(filename, "w", encoding="utf-8") as fileobj:
                fileobj.write(
                    "\n".join(str(length) + ";" + str(delay) for length, delay in data)
                )
            logger.info("Successfully wrote delay plot to '%s'", filename)
        except Exception as e:
            logger.error("Failed to write delay plot to '%s': %s", filename, e)

    # -------------------------------------------------------
    # Key bindings
    # -------------------------------------------------------
    def bind_keyboard_shortcuts(self):
        """Create bindings for key press events."""
        assert self.main_window is not None
        self.main_window.bind("<KP_Add>", lambda event: self.change_speed(25))
        self.main_window.bind("<KP_Subtract>", lambda event: self.change_speed(-25))
        self.main_window.bind("<Shift-KP_Add>", lambda event: self.change_speed(100))
        self.main_window.bind(
            "<Shift-KP_Subtract>", lambda event: self.change_speed(-100)
        )
        self.main_window.bind("<space>", self.toggle_pause)
        self.main_window.bind("<Left>", lambda event: self.set_seek(-20))
        self.main_window.bind("<Right>", lambda event: self.set_seek(20))
        self.main_window.bind("<Shift-Left>", lambda event: self.set_seek(-100))
        self.main_window.bind("<Shift-Right>", lambda event: self.set_seek(100))

    # -------------------------------------------------------
    # Run the GUI
    # -------------------------------------------------------
    def next_word(self, index: int = 0):
        """Update the GUI main frame for the given index. (loops by recursion)"""
        assert self.main_window is not None
        index = self.fast_fw_rw(index)
        self.set_index(index)
        if not self.is_paused:
            if index < len(self.text):
                self.line = self.text[index]
                mid_index = self.shared_helpers.get_mid_index(self.line)
                orp_index = self.shared_helpers.get_orp_index(mid_index)
                self.update_line(orp_index)
                self.effective_delay = self.delay_processor.get_effective_delay(
                    self.line
                )
                # Disable GUI output when delay plotting is enabled
                if self.cfg.write_delay_plot:
                    self.update_delay_plot()
                    self.main_window.after(int(0), self.next_word, index + 1)
                else:
                    self.main_window.after(
                        int(self.effective_delay), self.next_word, index + 1
                    )
            else:
                self.reset_line()
                if self.cfg.write_delay_plot:
                    self.write_plot_to_csv()
        else:
            self.main_window.after(100, self.next_word, index)

    def run(self, text):
        self.text = text

        self.build_main_window()
        self.build_main_frame()
        self.build_status_frame()
        self.update_status()

        assert self.main_window is not None

        self.is_paused = False
        self.is_rewind = False
        self.seek = 0
        # Start the animation after 1 second
        self.main_window.after(1000, self.next_word)

        self.bind_keyboard_shortcuts()

        self.main_window.focus_set()  # Ensure the window receives key events
        self.main_window.mainloop()  # Start the application


# -----------------------------------------------------------
# SPEEDREADER CLI
# -----------------------------------------------------------
class HelpersCLI:
    def __init__(self):
        pass

    def clear_screen(self):
        """Return the operating specific clear screen command."""
        if os.name in ("posix"):
            command = "clear"
        elif os.name in ("nt"):
            command = "cls"
        else:
            raise OSError(f"Unsupported operating system: {os.name}")
        run(command)

    def hide_cursor(self):
        sys.stdout.write("\033[?25l")

    def show_cursor(self):
        sys.stdout.write("\033[?25h")

    def get_terminal_dimensions(self) -> tuple[int, int]:
        """Return the dimensions of the terminal window."""
        width = os.get_terminal_size()[0]
        height = os.get_terminal_size()[1]
        return width, height

    def exit(self, interrupt: bool = False):
        self.clear_screen()
        self.show_cursor()
        if interrupt:
            raise SystemExit("\nOperation has been interruped by the user.")
        print("Done")


class TextProcessorCLI:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.helpers = HelpersCLI()
        self.shared_helpers = SharedHelpers()
        self.logger = logging.getLogger(__name__)

    def format_line(self, line: str) -> str:
        """Highlight the character at the optimal recognition point for a given string."""
        try:
            mid_index = self.shared_helpers.get_mid_index(line)
            orp_index = self.shared_helpers.get_orp_index(mid_index)
            orp_char = self.format_orp_char(line[orp_index])
            line = line[:orp_index] + orp_char + line[orp_index + 1 :]
        except ValueError as e:
            logger.error("Failed to highlight ORP-Character: %s", e)

        return line

    def format_orp_char(self, char: str) -> str:
        """Return the ANSI colored ORP characacter."""
        return f"\033[1;{self.cfg.orp_char_color}m{char}\033[0m"

    def center_vertically(self, height: int):
        """Position the cursor to the vertical center of the terminal window."""
        v_center = height // 2
        v_calibration = -3
        for i in range(v_center + v_calibration):
            print()

    def center_mark(self, width: int) -> str:
        """Return mark with leading whitespace and color formatting."""
        symbol = self.cfg.mark_symbol
        color = self.cfg.mark_color
        calibration = self.cfg.mark_calibration
        whitespace = " " * (width // 2 + calibration)
        return f"{whitespace}\033[1;{color}m{symbol}\033[0m"

    def get_leading_whitespace(self, line: str, width: int) -> str:
        """Return leading whitespace."""
        orp_index: int = self.shared_helpers.get_orp_index(
            self.shared_helpers.get_mid_index(line)
        )
        leading_chars: int = len(line[:orp_index])
        whitespace = " " * ((width // 2) - leading_chars)
        return whitespace

    def build_line(self, line: str, width: int) -> str:
        """Return the formatted and centered line."""
        leading_whitespace = self.get_leading_whitespace(line, width)
        formatted_line = self.format_line(line)
        return f"{leading_whitespace}{formatted_line}"

    def render_page(self, line: str):
        """Display a word or a group of words at the center of the screen."""
        width, height = self.helpers.get_terminal_dimensions()

        self.center_vertically(height)

        mark = self.center_mark(width)
        line = self.build_line(line, width)

        print(mark)  # Display top mark
        print(line)  # Display centered and formatted text
        print(mark)  # Display bottom mark


class SpeedreaderCLI:
    def __init__(self, words: list[str], cfg: Config, delay_processor: DelayProcessor):
        self.words: list[str] = words
        # Inject configuaration (single source of truth)
        self.cfg: Config = cfg
        # Inject delay processor
        self.delay_processor = delay_processor
        # Instantiate dependencies (composition)
        self.helpers: HelpersCLI = HelpersCLI()
        self.textprocessor: TextProcessorCLI = TextProcessorCLI(self.cfg)
        # Initialize state
        self.counter: int = 0
        self.iterator: int = 0
        self.candidates: list[str] = []
        self.line: str = ""

    def get_candidtes(self) -> list[str]:
        """Return candidate words."""
        return self.words[self.counter : self.counter + self.iterator + 1]

    def has_stop_chars(self) -> bool:
        """Return True if any but the last candidate word ends w/ stop chars."""
        return any(
            word.endswith(self.cfg.stop_chars)
            for word in self.candidates[: self.iterator - 1]
        )

    def has_punctuation_chars(self) -> bool:
        """Return True if any but the last candidate word ends w/ punctuation chars."""
        return any(
            word.endswith(self.cfg.punctuation_chars)
            for word in self.candidates[: self.iterator - 1]
        )

    def build_line(self) -> str:
        """Return line as a concatenated string of words."""
        return " ".join(self.words[self.counter : self.counter + self.iterator])

    def normalize_line(self):
        """Normalize line to match words per line (wpl) within constraints."""
        for i in reversed(range(cfg.wpl + 1)):
            self.iterator = i
            self.candidates = self.get_candidtes()
            self.line = self.build_line()
            if self.is_within_constraints():
                break
        else:
            self.line = self.words[self.counter]
            self.iterator = 1

    def fits_on_line(self) -> bool:
        """Return True if line length is within configured max chars per line."""
        return len(self.line) <= self.cfg.cpl

    def is_within_bounds(self) -> bool:
        """Return True if an index is within the wordlist."""
        return self.counter + self.iterator < len(self.words)

    def is_within_constraints(self) -> bool:
        """Return True if all of the constraints are matched."""
        constraints = [
            self.iterator > 1,
            self.is_within_bounds(),
            not self.has_stop_chars(),
            not self.has_punctuation_chars(),
            self.fits_on_line(),
        ]
        return all(constraints)

    def show_countdown(self, n: int | None = None):
        """Show a countdown timer for n seconds."""
        n = n if n else self.cfg.timer
        for i in reversed(range(1, n + 1)):
            self.helpers.clear_screen()
            number = str(i) if i != 1 else " "
            self.textprocessor.render_page(number)
            sleep(1)

    def run_loop(self):
        """Execute the main rendering loop until all words are processed."""
        while True:
            try:
                self.helpers.clear_screen()
                self.normalize_line()
                self.textprocessor.render_page(self.line)
                sleep(delay_processor.get_effective_delay(self.line))
            except KeyboardInterrupt:
                self.helpers.exit(interrupt=True)

            if self.counter == len(self.words) - 1:  # Ensure 'words' is accessible
                break

            self.counter += self.iterator

    def run(self):
        self.helpers.clear_screen()
        self.helpers.hide_cursor()
        self.show_countdown(self.cfg.timer)
        self.counter = 0
        self.run_loop()
        self.helpers.exit()


if __name__ == "__main__":
    # -------------------------------------------------------
    # Initialization
    # -------------------------------------------------------
    cfg = Config()
    ArgumentParser(cfg)
    set_log_level(cfg.log_level)
    features = FeatureImports()

    # -------------------------------------------------------
    # Load text and delay processing
    # -------------------------------------------------------
    words = get_text(features, filename=cfg.file, url=cfg.url).split()
    logging.debug("Loaded %s words into wordlist", len(words))

    delay_processor = DelayProcessor(cfg)
    delay_processor.set_base_delay()
    logging.debug("Base delay set to %s", cfg.base_delay)

    if cfg.recalculate_speed:
        logging.debug("Recalculating speed...")
        cfg.base_delay = delay_processor.get_compensated_delay(words)
        logging.debug("Base delay adjusted to %s", cfg.base_delay)
        cfg.speed = delay_processor.convert_delay_to_speed(cfg.base_delay)
        logging.debug("Speed adjusted to %s", cfg.speed)

    # -------------------------------------------------------
    # Run GUI / CLI
    # -------------------------------------------------------
    if cfg.use_gui:
        speedreader_gui = SpeedreaderGUI(delay_processor)
        speedreader_gui.run(words)
    else:
        input("Press enter to start your speadreading session...")
        disable_log_to_console()

        speedreader_cli = SpeedreaderCLI(words, cfg, delay_processor)
        speedreader_cli.run()
