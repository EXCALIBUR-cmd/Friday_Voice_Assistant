import pytest

from friday.intents import Intent, normalize, parse, strip_wake_word


@pytest.mark.parametrize(
    "said, expected",
    [
        ("Send a message to Mom saying I'm on my way.", Intent("send_message", {"contact": "mom", "message": "I'm on my way"})),
        ("send a whatsapp message to John saying hello there", Intent("send_message", {"contact": "john", "message": "hello there"})),
        ("WhatsApp Mani: dinner at 8", Intent("send_message", {"contact": "mani", "message": "dinner at 8"})),
        ("Tell dad that the car is fixed", Intent("send_message", {"contact": "dad", "message": "the car is fixed"})),
        ("Ask Neil to call me back", Intent("send_message", {"contact": "neil", "message": "call me back"})),
        ("Message mom", Intent("message_help")),
        ("Open YouTube.", Intent("open_website", {"name": "youtube", "url": "https://www.youtube.com"})),
        ("launch the calculator", Intent("open_app", {"name": "calculator"})),
        ("Open WhatsApp", Intent("open_app", {"name": "whatsapp"})),
        ("Play Believer by Imagine Dragons", Intent("play_music", {"query": "Believer by Imagine Dragons"})),
        ("play shape of you on spotify", Intent("play_music", {"query": "shape of you"})),
        ("Pause.", Intent("pause_music")),
        ("stop the music", Intent("pause_music")),
        ("resume", Intent("resume_music")),
        ("next song", Intent("next_track")),
        ("What's the weather in New Delhi?", Intent("weather", {"city": "new delhi"})),
        ("weather in dehradun today", Intent("weather", {"city": "dehradun"})),
        ("what's the weather", Intent("weather", {"city": ""})),
        ("Google the tallest building in India", Intent("search", {"query": "the tallest building in India"})),
        ("search for python decorators", Intent("search", {"query": "python decorators"})),
        ("who invented the telephone", Intent("search", {"query": "who invented the telephone"})),
        ("what time is it", Intent("time")),
        ("Goodbye.", Intent("exit")),
        ("stop", Intent("exit")),
        ("", Intent("empty")),
        ("  ...  ", Intent("empty")),
    ],
)
def test_parse(said, expected):
    assert parse(said) == expected


@pytest.mark.parametrize(
    "said",
    [
        "display settings",  # contains "play" but is not a play command
        "the context of this",  # contains "text"-like letters but not the word
        "stopwatch",  # not "stop"
    ],
)
def test_words_inside_other_words_do_not_trigger_commands(said):
    assert parse(said).name == "search"


def test_message_keeps_the_original_case():
    assert parse("message Mom saying Call ME").args["message"] == "Call ME"


def test_normalize():
    assert normalize("  Hello,   world!  ") == "Hello, world"


@pytest.mark.parametrize(
    "heard, woke, rest",
    [
        ("Friday, play Believer.", True, "play Believer"),
        ("Hey Friday", True, ""),
        ("friday what's the weather in Pune", True, "what's the weather in Pune"),
        ("it's Friday night", True, "night"),
        ("hello there", False, "hello there"),
    ],
)
def test_strip_wake_word(heard, woke, rest):
    assert strip_wake_word(heard) == (woke, rest)


def test_custom_wake_word():
    assert strip_wake_word("Jarvis, open YouTube", "jarvis") == (True, "open YouTube")
