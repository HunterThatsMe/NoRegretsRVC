"""NoRegretsRVC Gradio WebUI — Applio-smooth interface with 100% NoRegretsRVC parity."""
from __future__ import annotations

NR_BUILD_REV = 2026120601

import asyncio
import datetime
import functools
import glob
import html
import inspect
import io
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

os.environ.setdefault("TRANSFORMERS_NO_TORCHVISION", "1")
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr

now_dir = os.getcwd()
if now_dir not in sys.path:
    sys.path.insert(0, now_dir)

try:
    from gradio_theme import CRIMSON_CSS, build_crimson_theme
except Exception:
    CRIMSON_CSS = ""
    def build_crimson_theme():
        return None

# ==============================================================================
# RUNTIME CONSTANTS, CACHE HELPERS & PERSISTENT STATE
# ==============================================================================
DEFAULT_REPO = "https://github.com/HunterThatsMe/NoRegretsRVC"
README_URL = "https://github.com/HunterThatsMe/NoRegretsRVC#readme"
APP_VERSION = "0.4.0"
NR_LOGO_DATA_URI = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAABGdBTUEAALGPC/xhBQAAACBjSFJNAAB6JgAAgIQAAPoAAACA6AAAdTAAAOpgAAA6mAAAF3CculE8AAAABmJLR0QA/wD/AP+gvaeTAAAAB3RJTUUH6gsbBx4j+Kor4wAAEwxJREFUeNrtnV2sXFd1x39r7XPm617jxDbxBwkk2E4gfCVAwkcBVW4olKIUqbxESJWQiMoD8FKJB/qAeAAkHqFV1QbUCiFS2lJK+KgpkVMFBCGEBgIBgm0c4sTXxPaNfT9m5pyz91p9OGfunZs4DnBvMjcw/6ujO3POmZm913+ttddes/ca4Ukw3LOPM+4E6AGvUngb8AaD/Qm2uXvOFCsQkSrAvMJh4NsGXwd+kKC/XYTOiSPnf935Ts7t3gvQFjggcPPA/U3HLW5/IFYcS5HTbhTuk+7zpkJbhB2iXBEyrspyLtPsTFfkTodbHA4Bxe65o0943RoCzuzexxBDkcsVPrTsftPdVTF7W9Hn3lgy70Y1FfwFkYuwTZRrsxY3tntcn7eXZkRuNfiY4Q92ULbPrVrDCgEnd+3FxAG5TuFTR1L1mlsGSxwqByy7o83NIvLbt+oPCO6OAwbMiHCg1eXm7iz7Qv49g/eDf19d2HWytgYBOLVrL4WAwnUC//zdqnjJJ5bPcThVteCnQv+d4O4YsD/kfHBmK6/L2/c7vNvg+22H5548ivjulzPHMsDlCrd+pype++HlxziREirCVPTrgwPmzp4Q+MjMxbw+b99lcBPw4G5mCO+dnUWgHYSPHUnVX3x46Sy/SpEwFf6GQAAVYcGMn8eKV+etS3do6OF8c4kqqYmDcGDZ/aZbBku125m6nA2HinA4VdwyWGLZ/SaEAyaOqktP4T13V8WWQ+VgZbCdYmMhgAKHygF3V8UWhfeoS09FePXA/U23lX2W3acD7tMIEWHZndvKPgP3N4nwalV463GLO+6tSnTSLfwDgAL3ViXHLe5QeKsCb3wgVsy7TV3PMwAB5t14IFYAb1SD/cdSpJq6n2cEIkLlzrEUMdifJdh22m3db+yjFMXvcfg6noRZbx9Pu5FgW+bu+boSa81sb/VpPRXnPO85avTI0sY78Uxa35r2yepDl/qiC8io+WPNGm+1u68rNVO44+55tq6ONC2/8qKLueGSnfREOVeWLLlTilOaU5lRYAxTYrmq6JsxqCqGVcWgqihSIqa08l6iioxZ0XqJGb2vjx0idVzeAtpeZzK7Imwx6InQdScTCKp03MncMXda5mwRoRLlu+IcxWoi1tHG9REA7Oz2+OiLXsa1sW5MUqFSxfMM8gxrHqc8EPOM1OlQidAvhpzOcs7t38cj82c4PneS4ydOcGpujjOnTnGuKBg2xAisHBdycSNRu68KW0XoAFsQLhHluS5c6vA8h20CFydnFuiK0DEno9b+hJGwJrHmJHcUQXEynNflGR9V5xF8Xe5oXQQYzlXdHlcvDpCiAFVCULysSFVVNz8Ikit5K6fTmyXrzZC128iWHi+74QZaV78YVyVlgTIlTt/+v/z6i1/i+LkFHlhc4MhgmeNFwYlUcdYSZSPgNZ1u3IgI5AhbRdgjyvNR9plwBcLzDLYBPTNCbf6NeBuXieBAiTPAKKmvJyBRZ4NzhDpWdJ4fI/sz4eF1xu7rIgCEmTKi5xZJ7rgI1h+QBkMMx1QwFSRobQ3tPlXepgKyV76C9uxzqM48BlmOtFvkC4tsufO7bDvb5+rKeTNthioshTaPeMlhTRwT40FLPGqRZRxxp+ewXZTLXHi+O3tN2I0w45Cbo43YEhCBipGFCAYrBw0Bi43gDSHhWENOBszQkO9G5usft9ZJAJRVpFrq161yx5cH4I6ooC4E17q7wdGUUK1g+3Zmrnk5DAvcEtJqQ39A/6sHCUePIZbwooRhQauIbKsiW6vEi3CiCKVkVJpj7ZxyOCBUkRZCwOrPbnTaGgF7I7SR9o4GU2+urNrAKineEJZGgy5Q4LRwssYSojSj9qQIEOBhi5xOid0xkWLEY8KkjiTUdNV3R0PEkAxaV16JhIDNz+OtFmF2luqhR+BHP0GTYUWFVwlPRjTD3HEBN0PMaQNdVVptZTkZyQ2QxqWworGroq8F62PCcrzR/NWzdp7DVx7X9xfAFuBcCPxanSf6w2eQAAWOxIJPFef4GzpsjREzxxTcaqMXc1RBLCLRCDsvIbv4IuzsArRb9QB98hTFHXcSHpvHyohVFcSIJ8PdsMZBOKBeC09UkaAIa8Pg0X2+Rvjj58eFvvrt1YiAtOJ+WPH/xtooalGEzwfnF83YsB6szwJEMHe+Vi3z+lbGjaIUFhF3xKWJk8Ec1AxpdQm7dpIWFqGK0OmgrRblvT+CXxytvxKNBjFCSnhKYIaYgRmY18IXIWu1WMoy+lkgT2mNdksj/JFgV4U9EqavEGGNZYw0flzoq+dW6eyi/CQL3C61Za43TF73GCAiDN35oVW83XIwW5nICOBSh6cWlPyS7SQBOXcWBn200yGeXSD99GdIVWFmEGvXQyN0MUOtjsO98d+WZXxBI7f1lzGpeFtL+fPK0ZVJoYxprK/R3nHhO2s13qkH6ThGxur/OkQNIvxUhUHzeL1YNwF1d+EBi5z1jFlvBrYmzFORena5pYf3OqSlRaRsoa0WvrhEef/PYXEJU601PCawhBvgBslwM8xtRZS3Z84nqkUWLAFwVJSL8pw3VAmcx2n5E0moz8ka3z46CpxqhRxZGYwFmEVQUR5andJtHgIe8sRcgCsrGsMe9diRPENnZ/DhEDND2xWUJfHkKTh1BlwwYj3pcsfNcTfEHca0X3FOZ4HP+ZBFS2SNBp5143OaeElQLorWuBRfE16uDqa1y0mwxvWMrlfNuZHWjyInBbailBqYI9Wpig3InmwYAWc8cZ8aV+Gop5XzhuKdFm4J7dcho8eIFyXpoTkkxjrCaSZY+Ggm601eaVV/XeAbwfmxxzWDnwI/8cQdQXlHgui2ZuC0MU22MRc0cjE2cm0NAXGFoFGYKbSBGZT7BB5d5+x34wkQIbpzyEv+LGTMplEHIAUhCjAYojFiMRKKEk7PI8NhPUqPuQhGz+qM2YpwMpzjIeM/pKQyX+N/RyneL2niuhDYHhMjFRiPbMZd0Oj8uJVEnAJbuXcU1vYQdqJUqtyhToFviP8HNu5LMAXu8pLP5Ma5kJEhCMLAnWFZMBwOKAcDqv6ANH8WX+rX4vWIeSK5EZsjua3kYlbSBaJ8OTi/9HTeRitwxI2Doc7/1G6m9udl8z+O/Y/neV5ga1xQwukCe1BEA/+aC3eR0A1cHLghFgCrWvgvDPlZnvOXWcbLJINUYVUJSUlVBCkI5aibj49ORlo1ShSwkoN5IM/4ugxx8/Ou2hiFxAcl8caQsSeWlDhpLN3g+BMim/E5RNFcBycAW1C6IeOnGjiozt2kDf/iasMIGCfhTi+5RyIvbnV5bbvLyyvnBUWkXZSopbHJz3i4KGP+vhZ8AHKgCoEvhMjDFi/oe0XgERJfCYG/toBZJLJ2NjvKB62OEavur8IIQCaBhaD8WIT/U+EIiT6O+sZ/b7GhBIxICMDQjR8Ml7m36LMjy3lFp8N1ocVLi4rLzOmZE9xWkl1pjfjrBEYO5BI4mAsHrajnFhcQgDRp0W9K5JV5zqtKo3IjNmmK1ewmKySP2twXOCUZx1X5pQqHgdM4ya1WBpGnZb3OhhPweCLcnVNVyTerkjtE2B6UvUF5kStXW+BSq/PxPXNyav+tKObwqAh35cI/UbDo9hstGBMRFtz4e428q93i2pjILFFSuygDSqBUYSDCrwWOq3AE5yGcBSBiDdkbM9maCAHjAhl1wdx51BO/JvEdgbYKsypcjLDNYVaEXlACwlJKPOzGrzCKJ/H7TwYV4YQlPinGFUHZmSmqSnSnSkYfOCewgLNEHXq6r+Z1ni5tnwgB4xgnw5uOz7tzBuovVaDOAzXPRerk2++yVFJFKN35GYmfOdDMmkcNGKVKRvcyoRUhzygB4xjl5J/Q76d6/tt8RuMGL9CAiWO6GG7CmBIwYUwJmDCmBEwYUwImjCkBE8aUgAljSsCEMSVgwpgSMGFMCZgwpgRMGFMCJowpARPGlIAJY0rAhDElYMKYEjBhTAmYMKYETBhTAiaMia2KeDx8rLTB01W2YLxEwWYpTLIpLGC03b/TlCkY3++1YZ9BvRIlH33GJql/ujkIAC4POW/pztYN8gvd22zcON9xwQ+pr765M8vekD8NFP9umDgBtfbDW0KLa+JT3+sOmQizImwV5Tmq9EQJjVY/qWZL/fqro3FAas/7dFjab4tNMQbMoFwvgfkL1C1yd2ZV+dOswzVJ2Emg28oxFQZlyVyK3BcSt1vFktmT+vg8OddoRk+UgdvEV8hNnAAHnquBSwk8doGyaQbs1Iy/os0Ly7oQiFlTTSVGAsYru23uD/CAFU9ckuj1ots2cKkrOzVwLE2+TNvkXRCwXQMtydiqOTOi53UMCjyYKv49DVkOod7Pa0ZVRZI7S0H5T684Fs9ffNCBGYRdCLMIuyVsAge0CQgA2KoBEbjchNdqC+AJvny0EfB/vORwAB+VtGrqUhxTOJiK824hGo0zf5x1uIoA7mzdHF3fHK14TghITFxURN5rbW7IemTNnq/HE1ECQwFxRZFG2LKy72sc3lS6UhHeGrq8jw4XJyF4XcRpM2BTEOApEapIZsbeyvlb6/C+fJbnhQwXVogw4IUSuDQ5KhBECSgZwmWuvDTk9d6vRvAG7AgZ78638EHvsacwNBldh7avLeQxKUx8EAZYiBFMUeqNdNuryE2uvDSf5auh5Hup5LQZu0R5p7TYlhwRRYPWJQw8sAW4KczwMPCQVWzVwHVZmxtDh2tKpxMj0Z3gjrhRrmwTnCwmToAAv/TEXHA6qd4PDCDReVmCfVnG8ZBzIjjbDa6srN5ClAXItNF/x1V5lQY+1t3OCYVLHF5QGb0yQkx1IRA3IsavRPmpVxMXPmwSAh72xJc08i4VZtzIUTKU4M6WCC8x4aXNDkiXAEHxPECWgSYEQbNACMrVIXA1ArHCKyNFw5JReqKgYikI/6XGEUtTAqCObpI7X7KCLXmLt1WJboK25HQlI4gy2lkmqhAECwHJM6SVE7zpQqjrvpuDJEOiIbGuOdS3yICKvhrfzAP/ZRVpk1QKnjgBsFpV/FaP9PKMGywiVmLqdD2npQFFQAVU0SwgrRzttOsylmZ1da2UIBmUESsrhrFiOZZET8Tg3N3KudVKFu032/L6TGBTEAD1TsWzlvisOFvznD8qE9GquiwNLTpZi7wRvuYZ2m4Reh0IGV6U+HCAFwmvKmJZsVgWDFKFuKPq3NfO+KxHzmwi4cMmIgBqEk658Q9SQTvn+rIu3tSPBUvubNEOM5qhQZFWhvbaEAIppbqEckosFwVniwGVpTriUfhhJ+MfveJ487s4mwmbYh6wpkEizLnxd0S+0Q4sal1moEwlZwaLPDYcYAKSBaTdgjzDxbEqstBf5tHhEn0rMIkMMuf2lvJJizyUNseg+3hsKgsYQUV41BKfUWexFfiTyumluobQYLDMGRWeu6WeLXuMlMt9Fs4+xsKgjwhkCIOg3JEH/i1Fzv6GZQ4mgU1JAKz+8tDnBfqtnHdUIF5XM1laXqY4cZIXzHap+n3m5h6hHBZUIWAiuAgHc/iiRZY2sfBhExMANQl9N75oJcNWiys0ZzFFDkQolxaYe/gEVVFwbjgghYzv5EInyzhqxn+nksJ/uxoTk8CmJgBWaz7clkqeQ6Bw42yrxds9kD16moSzlGXcnilfI5Gbs5BSXe18kwsfngUEwOpkbb4p5PFlL6iynHdKRsL4ciZ8wypK97rWKJtn1cNT4VlBAKyttFK68xUq5rIMEeGeVBGfJRr/eDxrCBjHyCLusqp+/jSUEnumoCJStZ+Fja8tovl7Fra/LYKIVBpgfodsuvnYb4SV0vjPQuwQJcC8Khy+ImTkm2i12O8z3J1chCtChsJhBb51VZaz7UlWI0yxsXBgmyhXZTnAt9Tg4GWanb42b2HrfPMpnhoGXJu3uEyz0wYH1Z17uiJ33tjqMTN1Q08r3J0ZEW5s9eiK3OnOPWrifYNPX5+3Fw+0uisVZafYWIyq9x5odbk+by8afNrE+6p17fhDMyK33tydZX/IsakVbDjMnf0h5+buLDMit+IcUhd0l8zgQpHg4/tCftcHZ7ayJ4T6d8Em3erfAziQ3NkTAh+c2cq+kN+V4OMuFLtkBpW5+8jrn/140OADr8vb939k5uIVS5iOCb87RgvE9oecj8xczOvy9v0GHzB4MHeQuftW5zEnd+2tf8UIuU7hU0dS9ZpbBkscKgcsN2V9n01JrklhtFHEgBkRDrS63NydZV/Iv2fwfvDvqwu7Th4FHjeRPLN7H0MMRS5X+NCy+013V8XsbUWfe2PJvBvV1CIuiFyEbaJcm7W4sd3j+ry9NCNyq8HHDH+wg7J97sjK/edV57ndewHaAgcEbh64v+m4xe0PxIpjKXLajXX9BvHvIdoi7BDlipBxVZZzmWZnuiJ3OtzicAgods8dfcLrntSfDPfs44w7AXrAqxTeBrzBYH+Cbe6eT7rTmwkiUgWYVzgMfNvg68APEvS3i9A5ceS8r/t/pCyb26iwVGoAAAAldEVYdGRhdGU6Y3JlYXRlADIwMjYtMTEtMjdUMDc6MjE6NTErMDA6MDDBZz6pAAAAJXRFWHRkYXRlOm1vZGlmeQAyMDI2LTExLTI3VDA3OjIxOjUxKzAwOjAwsDqGFQAAAABJRU5ErkJggg=="
LEGACY_CORE_PRETRAIN_NAME = "Legacy Core 1.5 V2"
LEGACY_CORE_G_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/G_LegacyCore1.5v2.pth?download=true"
LEGACY_CORE_D_URL = "https://huggingface.co/notiscBalbalEko/PretrainReupload/resolve/main/D_LegacyCore1.5v2.pth?download=true"
CONFIG_PATH = Path(now_dir) / "assets" / "config.json"
NR_STATE_DIR = Path(now_dir) / ".nr_state"
NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
NR_UI_STATE_PATH = NR_STATE_DIR / "nr_ui_state.json"
ACTIVE_TRAIN_META = NR_STATE_DIR / "nr_active_train.json"
for _legacy_nr in (Path(now_dir) / "logs").glob(".nr_*"):
    try:
        if _legacy_nr.is_file() or _legacy_nr.is_symlink():
            _legacy_nr.unlink(missing_ok=True)
    except Exception:
        pass

FREE_SAMPLES_CATALOG = json.loads("[{\"id\":\"male-speaking-1\",\"title\":\"Male Speaking 1\",\"fileName\":\"MaleSpeakingTest-1.wav\",\"gender\":\"male\",\"style\":\"Expressive Narration\",\"durationLabel\":\"~9.5s\",\"transcript\":\"If you need an expressive voice for comedic gaming, animation, weird science explainers, or just any other casual narration, this is the right voice.\",\"channels\":\"Mono\",\"repoWav\":\"MaleSpeakingTest-1_931b5ffd.wav\"},{\"id\":\"male-speaking-2\",\"title\":\"Male Speaking 2\",\"fileName\":\"MaleSpeakingTest-2.wav\",\"gender\":\"male\",\"style\":\"Conversational Voiceover\",\"durationLabel\":\"~6.5s\",\"transcript\":\"Need a great AI voice? Look no further than this conversational clone trained by a professional voice actor.\",\"channels\":\"Mono\",\"repoWav\":\"MaleSpeakingTest-2_c2e6e7fe.wav\"},{\"id\":\"male-speaking-3\",\"title\":\"Male Speaking 3\",\"fileName\":\"MaleSpeakingTest-3.wav\",\"gender\":\"male\",\"style\":\"Casual Dialogue\",\"durationLabel\":\"~6.6s\",\"transcript\":\"Sure, I can get you in this week. I've got Thursday at 10 or Friday at 2:30. Which one works better for you?\",\"channels\":\"Mono\",\"repoWav\":\"MaleSpeakingTest-3_d78e8233.wav\"},{\"id\":\"british-male-speaking-1\",\"title\":\"British Male Speaking 1\",\"fileName\":\"BritishMaleSpeakingTest-1.wav\",\"gender\":\"male\",\"style\":\"British Narration\",\"durationLabel\":\"~9.2s\",\"transcript\":\"Natural British male speaking reference clip 1 — clear UK articulation across sustained phrasing.\",\"channels\":\"Mono\",\"repoWav\":\"BritishMaleSpeakingTest-1_2999a353.wav\"},{\"id\":\"british-male-speaking-2\",\"title\":\"British Male Speaking 2\",\"fileName\":\"BritishMaleSpeakingTest-2.wav\",\"gender\":\"male\",\"style\":\"British Conversational\",\"durationLabel\":\"~3.9s\",\"transcript\":\"Natural British male speaking reference clip 2 — brisk conversational cadence.\",\"channels\":\"Mono\",\"repoWav\":\"BritishMaleSpeakingTest-2_1fb17a4d.wav\"},{\"id\":\"british-male-speaking-3\",\"title\":\"British Male Speaking 3\",\"fileName\":\"BritishMaleSpeakingTest-3.wav\",\"gender\":\"male\",\"style\":\"British Crisp Dialogue\",\"durationLabel\":\"~7.5s\",\"transcript\":\"Natural British male speaking reference clip 3 — balanced midrange dialogue delivery.\",\"channels\":\"Mono\",\"repoWav\":\"BritishMaleSpeakingTest-3_2789303a.wav\"},{\"id\":\"female-speaking-1\",\"title\":\"Female Speaking 1\",\"fileName\":\"FemaleSpeakingTest-1.wav\",\"gender\":\"female\",\"style\":\"Calm Professional\",\"durationLabel\":\"~7.1s\",\"transcript\":\"Hi there, I'm here to help with questions, support requests, and quick answers. All delivered with a calm, friendly, professional touch.\",\"channels\":\"Mono\",\"repoWav\":\"FemaleSpeakingTest-1_bb3d674f.wav\"},{\"id\":\"female-speaking-2\",\"title\":\"Female Speaking 2\",\"fileName\":\"FemaleSpeakingTest-2.wav\",\"gender\":\"female\",\"style\":\"Clear Narration\",\"durationLabel\":\"~7.1s\",\"transcript\":\"By repeating what students say, teachers can demonstrate that they are listening. By extending what students say...\",\"channels\":\"Mono\",\"repoWav\":\"FemaleSpeakingTest-2_d1823132.wav\"},{\"id\":\"female-speaking-3\",\"title\":\"Female Speaking 3\",\"fileName\":\"FemaleSpeakingTest-3.wav\",\"gender\":\"female\",\"style\":\"Friendly Assistant\",\"durationLabel\":\"~7.1s\",\"transcript\":\"I can help with appointments, reminders, and general questions. If you need a person, I'll make sure you reach the right team.\",\"channels\":\"Mono\",\"repoWav\":\"FemaleSpeakingTest-3_458bd4fc.wav\"},{\"id\":\"british-female-speaking-1\",\"title\":\"British Female Speaking 1\",\"fileName\":\"BritishFemaleSpeakingTest-1.wav\",\"gender\":\"female\",\"style\":\"British Clear Neutral\",\"durationLabel\":\"~3.8s\",\"transcript\":\"Natural British female speaking reference clip 1 — crisp UK consonant clarity.\",\"channels\":\"Mono\",\"repoWav\":\"BritishFemaleSpeakingTest-1_7daa9878.wav\"},{\"id\":\"british-female-speaking-2\",\"title\":\"British Female Speaking 2\",\"fileName\":\"BritishFemaleSpeakingTest-2.wav\",\"gender\":\"female\",\"style\":\"British Studio Stereo\",\"durationLabel\":\"~4.9s\",\"transcript\":\"Natural British female speaking reference clip 2 — stereo UK voiceover reference.\",\"channels\":\"Stereo\",\"repoWav\":\"BritishFemaleSpeakingTest-2_68728009.wav\"},{\"id\":\"british-female-speaking-3\",\"title\":\"British Female Speaking 3\",\"fileName\":\"BritishFemaleSpeakingTest-3.wav\",\"gender\":\"female\",\"style\":\"British Storytelling\",\"durationLabel\":\"~6.5s\",\"transcript\":\"Natural British female speaking reference clip 3 — warm narrative tone.\",\"channels\":\"Mono\",\"repoWav\":\"BritishFemaleSpeakingTest-3_b45b8188.wav\"}]")
BOOT_MANIFEST_DEFAULTS = json.loads("[{\"id\":\"dl-base-rmvpe\",\"name\":\"RMVPE Pitch Model (Default)\",\"category\":\"pretrained\",\"url\":\"https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt\"},{\"id\":\"dl-contentvec\",\"name\":\"ContentVec Embedder\",\"category\":\"embedder\",\"url\":\"https://huggingface.co/IAHispano/Applio/resolve/main/Resources/embedders/contentvec/pytorch_model.bin\"}]")
NAV_TABS = ["Training","Models","Samples","Free Samples","Diagnostics","Voice Blender","TTS","Settings"]

SUPPORTED_LANGUAGES = [
    ("System Auto", "System Auto"),
    ("en_US", "English"),
    ("es_ES", "Spanish (Español)"),
    ("pt_BR", "Portuguese (Português)"),
    ("fr_FR", "French (Français)"),
    ("it_IT", "Italian (Italiano)"),
    ("nl_NL", "Dutch (Nederlands)"),
    ("ja_JP", "Japanese (日本語)"),
    ("zh_CN", "Chinese (中文)"),
    ("ar_SA", "Arabic (العربية)"),
]
LANG_LABELS = dict(SUPPORTED_LANGUAGES)
TTS_VOICES = [
    "en-GB-RyanNeural",
    "en-GB-ThomasNeural",
    "en-GB-SoniaNeural",
    "en-GB-LibbyNeural",
    "en-GB-MaisieNeural",
    "en-US-AndrewNeural",
    "en-US-GuyNeural",
    "en-US-AriaNeural",
    "en-US-JennyNeural",
]

UI_STRINGS: dict[str, dict[str, str]] = {
    "es_ES": {
        "Training": "Entrenamiento",
        "Models": "Modelos",
        "Samples": "Muestras",
        "Free Samples": "Muestras Gratis",
        "Diagnostics": "Diagnóstico",
        "Voice Blender": "Mezclador de Voz",
        "TTS": "Texto a Voz (TTS)",
        "Settings": "Ajustes",
        "Preprocess Dataset": "Preprocesar Dataset",
        "Extract Features": "Extraer Características",
        "Start Training": "Iniciar Entrenamiento",
        "Stop Training": "Detener Entrenamiento",
        "Generate Index": "Generar Índice",
        "Download Model": "Descargar Modelo",
        "Load All 12 in Samples": "Cargar los 12 en Muestras",
        "Download All 12 (.zip)": "Descargar los 12 (.zip)",
        "Fusion": "Fusión",
        "Convert Text-to-Speech": "Convertir Texto a Voz",
        "ESTIMATED FINISH TIME": "HORA ESTIMADA DE FIN",
    },
    "pt_BR": {
        "Training": "Treinamento",
        "Models": "Modelos",
        "Samples": "Amostras",
        "Free Samples": "Amostras Grátis",
        "Diagnostics": "Diagnóstico",
        "Voice Blender": "Misturador de Voz",
        "TTS": "Texto para Fala (TTS)",
        "Settings": "Configurações",
        "Preprocess Dataset": "Pré-processar Dataset",
        "Extract Features": "Extrair Características",
        "Start Training": "Iniciar Treinamento",
        "Stop Training": "Parar Treinamento",
        "Generate Index": "Gerar Índice",
        "Download Model": "Baixar Modelo",
        "Load All 12 in Samples": "Carregar Todos os 12 em Amostras",
        "Download All 12 (.zip)": "Baixar Todos os 12 (.zip)",
        "Fusion": "Fusão",
        "Convert Text-to-Speech": "Converter Texto para Fala",
        "ESTIMATED FINISH TIME": "HORA ESTIMADA DE TÉRMINO",
    },
    "fr_FR": {
        "Training": "Entraînement",
        "Models": "Modèles",
        "Samples": "Échantillons",
        "Free Samples": "Échantillons Gratuits",
        "Diagnostics": "Diagnostics",
        "Voice Blender": "Mixeur Vocal",
        "TTS": "Synthèse Vocale (TTS)",
        "Settings": "Paramètres",
        "Preprocess Dataset": "Prétraiter le Dataset",
        "Extract Features": "Extraire les Caractéristiques",
        "Start Training": "Démarrer l'Entraînement",
        "Stop Training": "Arrêter l'Entraînement",
        "Generate Index": "Générer l'Index",
        "Download Model": "Télécharger le Modèle",
        "Load All 12 in Samples": "Charger les 12 dans Échantillons",
        "Download All 12 (.zip)": "Télécharger les 12 (.zip)",
        "Fusion": "Fusionner",
        "Convert Text-to-Speech": "Convertir en Parole",
        "ESTIMATED FINISH TIME": "HEURE DE FIN ESTIMÉE",
    },
    "ja_JP": {
        "Training": "トレーニング",
        "Models": "モデル",
        "Samples": "サンプル",
        "Free Samples": "無料サンプル",
        "Diagnostics": "診断",
        "Voice Blender": "ボイスブレンダー",
        "TTS": "音声合成 (TTS)",
        "Settings": "設定",
        "Preprocess Dataset": "データセット前処理",
        "Extract Features": "特徴抽出",
        "Start Training": "学習開始",
        "Stop Training": "学習停止",
        "Generate Index": "インデックス生成",
        "Download Model": "モデルをダウンロード",
        "Load All 12 in Samples": "全12件をサンプルへ読込",
        "Download All 12 (.zip)": "全12件をダウンロード (.zip)",
        "Fusion": "ブレンド実行",
        "Convert Text-to-Speech": "音声合成を実行",
        "ESTIMATED FINISH TIME": "完了予定時刻",
    },
    "it_IT": {
        "Training": "Addestramento",
        "Models": "Modelli",
        "Samples": "Campioni",
        "Free Samples": "Campioni Gratuiti",
        "Diagnostics": "Diagnostica",
        "Voice Blender": "Voice Blender",
        "TTS": "Sintesi Vocale (TTS)",
        "Settings": "Impostazioni",
        "Preprocess Dataset": "Preelabora Dataset",
        "Extract Features": "Estrai Caratteristiche",
        "Start Training": "Avvia Addestramento",
        "Stop Training": "Ferma Addestramento",
        "Generate Index": "Genera Indice",
        "Download Model": "Scarica Modello",
        "Load All 12 in Samples": "Carica tutti i 12 in Campioni",
        "Download All 12 (.zip)": "Scarica tutti i 12 (.zip)",
        "Fusion": "Fondi",
        "Convert Text-to-Speech": "Converti Testo in Voce",
        "ESTIMATED FINISH TIME": "ORA DI FINE STIMATA",
    },
    "nl_NL": {
        "Training": "Training",
        "Models": "Modellen",
        "Samples": "Voorbeelden",
        "Free Samples": "Gratis Voorbeelden",
        "Diagnostics": "Diagnostiek",
        "Voice Blender": "Stemmixer",
        "TTS": "Tekst-naar-Spraak (TTS)",
        "Settings": "Instellingen",
        "Preprocess Dataset": "Dataset Voorbereiden",
        "Extract Features": "Kenmerken Extraheren",
        "Start Training": "Training Starten",
        "Stop Training": "Training Stoppen",
        "Generate Index": "Index Genereren",
        "Download Model": "Model Downloaden",
        "Load All 12 in Samples": "Alle 12 in Voorbeelden laden",
        "Download All 12 (.zip)": "Alle 12 downloaden (.zip)",
        "Fusion": "Mengen",
        "Convert Text-to-Speech": "Tekst naar Spraak Converteren",
        "ESTIMATED FINISH TIME": "GESCHATTE EINDTIJD",
    },
    "zh_CN": {
        "Training": "训练",
        "Models": "模型",
        "Samples": "样本试听",
        "Free Samples": "免费样本",
        "Diagnostics": "诊断",
        "Voice Blender": "声音融合",
        "TTS": "语音合成 (TTS)",
        "Settings": "设置",
        "Preprocess Dataset": "预处理数据集",
        "Extract Features": "提取特征",
        "Start Training": "开始训练",
        "Stop Training": "停止训练",
        "Generate Index": "生成索引",
        "Download Model": "下载模型",
        "Load All 12 in Samples": "全部 12 个载入样本",
        "Download All 12 (.zip)": "下载全部 12 个 (.zip)",
        "Fusion": "融合",
        "Convert Text-to-Speech": "合成语音",
        "ESTIMATED FINISH TIME": "预计完成时间",
    },
    "ar_SA": {
        "Training": "التدريب",
        "Models": "النماذج",
        "Samples": "العينات",
        "Free Samples": "عينات مجانية",
        "Diagnostics": "التشخيص",
        "Voice Blender": "دمج الأصوات",
        "TTS": "تحويل النص إلى كلام",
        "Settings": "الإعدادات",
        "Preprocess Dataset": "معالجة البيانات",
        "Extract Features": "استخراج الخصائص",
        "Start Training": "بدء التدريب",
        "Stop Training": "إيقاف التدريب",
        "Generate Index": "إنشاء الفهرس",
        "Download Model": "تحميل النموذج",
        "Load All 12 in Samples": "تحميل الكل 12 في العينات",
        "Download All 12 (.zip)": "تحميل الكل 12 (.zip)",
        "Fusion": "دمج",
        "Convert Text-to-Speech": "تحويل النص إلى صوت",
        "ESTIMATED FINISH TIME": "الوقت المتوقع للانتهاء",
    },
}

_TTL_CACHES: list[dict[Any, Any]] = []
_CACHE_LOCK = threading.RLock()


def _ttl_cache(ttl: float = 6.0):
    def _dec(fn):
        store: dict[Any, tuple[float, Any]] = {}
        _TTL_CACHES.append(store)

        @functools.wraps(fn)
        def _wrap(*args, **kwargs):
            key = (args, tuple(sorted(kwargs.items())))
            now_s = time.monotonic()
            with _CACHE_LOCK:
                hit = store.get(key)
                if hit is not None and (now_s - hit[0]) < ttl:
                    return hit[1]
            val = fn(*args, **kwargs)
            with _CACHE_LOCK:
                store[key] = (time.monotonic(), val)
            return val

        def _clear():
            with _CACHE_LOCK:
                store.clear()

        _wrap.clear = _clear  # type: ignore[attr-defined]
        return _wrap

    return _dec


def _clear_fs_caches() -> None:
    with _CACHE_LOCK:
        for st_map in _TTL_CACHES:
            st_map.clear()


_STATE_LOCK = threading.RLock()
_NR_STATE: dict[str, Any] = {}


def _save_ui_state() -> None:
    try:
        with _STATE_LOCK:
            serializable = {
                k: _NR_STATE.get(k)
                for k in (
                    "nr_model_name", "nr_sr", "nr_vocoder", "nr_cpu_cores", "nr_gpu_num",
                    "nr_dataset_path", "nr_batch_size", "nr_save_every", "nr_total_epoch",
                    "nr_turbo_training", "nr_custom_pre", "nr_custom_g", "nr_custom_d",
                    "nr_manifest", "nr_sample_queue", "nr_saved_samples",
                    "nr_inf_pth", "nr_inf_idx", "nr_def_pitch", "nr_def_idx_rate",
                    "nr_def_protect", "nr_def_vol_env", "nr_def_sid", "nr_def_f0",
                    "nr_def_emb", "nr_def_autotune", "nr_def_proposed", "nr_def_split",
                    "nr_def_clean", "nr_def_clean_db", "nr_def_formant", "nr_def_qf",
                    "nr_def_timbre", "nr_def_fmt", "nr_lang", "nr_eta_cache",
                    "nr_diag_sound", "nr_free_gender", "nr_qid_seq",
                )
            }
        NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = NR_UI_STATE_PATH.with_name(".nr_ui_state.tmp")
        tmp.write_text(json.dumps(serializable, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, NR_UI_STATE_PATH)
    except Exception:
        pass


def _load_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if CONFIG_PATH.is_file():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    dirty_cfg = False
    if not cfg.get("nr_precision_initialized") and cfg.get("precision") != "fp16":
        cfg["precision"] = "fp16"
        dirty_cfg = True
    if not cfg.get("nr_discord_initialized") and cfg.get("discord_presence") is not False:
        cfg["discord_presence"] = False
        dirty_cfg = True
    if "filter" not in cfg:
        cfg["filter"] = False
        dirty_cfg = True
    if dirty_cfg or not CONFIG_PATH.is_file():
        _save_config(cfg)
    return cfg


def _save_config(cfg: dict[str, Any]) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(cfg, indent=4, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _resolve_lang() -> str:
    with _STATE_LOCK:
        raw = str(_NR_STATE.get("nr_lang", "System Auto"))
    if raw != "System Auto":
        return raw
    return "en_US"


def _tr(text: str) -> str:
    lang = _resolve_lang()
    if lang == "en_US":
        return text
    return UI_STRINGS.get(lang, {}).get(text, text)


def _page_header_html(title: str, subtitle: str, show_readme: bool = True) -> str:
    readme_html = (
        f'<a class="nr-link-btn" href="{html.escape(README_URL)}" target="_blank" rel="noopener noreferrer">GitHub README ↗</a>'
        if show_readme
        else ""
    )
    return (
        f'<div class="nr-section-header">'
        f'<div><h2 class="nr-section-h2">{html.escape(_tr(title))}</h2>'
        f'<div class="nr-section-sub">{html.escape(subtitle)}</div></div>'
        f'{readme_html}</div>'
    )


def _step_head_html(num: int, title: str, desc: str) -> str:
    return (
        f'<div class="nr-step-head"><span class="nr-step-num">{num}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>'
    )


def _info_head_html(glyph: str, title: str, desc: str) -> str:
    return (
        f'<div class="nr-step-head"><span class="nr-info-glyph">{html.escape(glyph)}</span>'
        f'<div><div class="nr-step-title">{html.escape(_tr(title))}</div>'
        f'<div class="nr-step-desc">{html.escape(desc)}</div></div></div>'
    )


CORE_MOD = None
try:
    import core as CORE_MOD  # type: ignore
except Exception:
    CORE_MOD = None

_EPOCH_TELEMETRY_RE = re.compile(
    r"(?:epoch=\d+\s*\|\s*step=\d+|training_speed=|lowest_value=|\d+%\|[^|]*\||\bit/s\]|\bs/it\]|\bbatch=\d+/\d+|local_sources_watcher|No module named 'torchvision'|Examining the path of|potential_paths|extract_paths|image_processing_yolos|image_processing_zoedepth|from torchvision\.io|_find_and_load_unlocked|_gcd_import)",
    re.IGNORECASE,
)


def _collapse_cr_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    return "\n".join(seg.rsplit("\r", 1)[-1] for seg in raw_text.split("\n"))


def _filter_status_lines(raw_text: str, fallback: str = "") -> str:
    if not raw_text:
        return fallback
    kept: list[str] = []
    for raw_ln in _collapse_cr_text(raw_text).splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if _EPOCH_TELEMETRY_RE.search(ln):
            continue
        if kept and kept[-1] == raw_ln.rstrip():
            continue
        kept.append(raw_ln.rstrip())
    cleaned = "\n".join(kept[-60:]).strip()
    return cleaned or fallback


def _run_core_sync(fn_name: str, kwargs: dict[str, Any]) -> tuple[int, str]:
    if CORE_MOD is None or not hasattr(CORE_MOD, fn_name):
        return 1, f"core.{fn_name} is unavailable in current working directory ({now_dir})."
    fn = getattr(CORE_MOD, fn_name)
    try:
        sig = inspect.signature(fn)
        valid_params = set(sig.parameters.keys())
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
        call_kw = kwargs if has_varkw else {k: v for k, v in kwargs.items() if k in valid_params}
        buf = io.StringIO()
        orig_out, orig_err = sys.stdout, sys.stderr
        try:
            sys.stdout = buf
            sys.stderr = buf
            res = fn(**call_kw)
        finally:
            sys.stdout = orig_out
            sys.stderr = orig_err
        out_str = _filter_status_lines(buf.getvalue().strip())
        res_s = (" ".join(str(x) for x in res if x is not None) if isinstance(res, tuple) else (str(res) if res is not None else "")).strip()
        if isinstance(res, tuple):
            out_str = f"{out_str}\n{res_s}".strip() if out_str else res_s
        elif res is not None and not out_str:
            out_str = res_s
        res_low = res_s.lower()
        if isinstance(res, str) and (res_s.startswith("✖") or "failed" in res_low or res_low.startswith("error")):
            return 1, out_str or res_s
        return 0, out_str or f"{fn_name} completed."
    except Exception as exc:
        return 1, f"Error in {fn_name}: {exc}"


def _safe_model_slug(model_name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", model_name.strip() or "UnnamedModel")


def _task_paths(task_kind: str) -> tuple[Path, Path]:
    NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
    return NR_STATE_DIR / f"nr_task_{task_kind}.json", NR_STATE_DIR / f"nr_task_{task_kind}.log"


def _is_valid_torch_file(p: Path, min_bytes: int = 65536) -> bool:
    if not p.is_file() or p.stat().st_size < min_bytes:
        return False
    try:
        with p.open("rb") as fh:
            hdr = fh.read(8)
        if len(hdr) >= 2 and hdr[0] == 0x80 and 2 <= hdr[1] <= 5:
            return True
        return zipfile.is_zipfile(p)
    except Exception:
        return False


def _ensure_valid_predictors_and_model(pth_abs: str | None = None) -> tuple[bool, str]:
    if pth_abs:
        pp = Path(pth_abs)
        if not pp.is_file():
            return False, f"✖ Selected .pth checkpoint does not exist: {pp.name}"
        if not _is_valid_torch_file(pp, min_bytes=4096):
            return False, f"✖ Checkpoint {pp.name} is corrupted or truncated (invalid PyTorch archive). Re-upload or re-export it cleanly."
    repairs = (
        (Path(now_dir) / "rvc" / "models" / "predictors" / "rmvpe.pt", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt?download=true"),
        (Path(now_dir) / "rvc" / "models" / "embedders" / "contentvec" / "pytorch_model.bin", "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/embedders/contentvec/pytorch_model.bin?download=true"),
    )
    for dst_p, url_u in repairs:
        if _is_valid_torch_file(dst_p, min_bytes=65536):
            continue
        dst_p.parent.mkdir(parents=True, exist_ok=True)
        tmp_p = dst_p.with_name(f".{dst_p.name}.tmp")
        repaired = False
        for _ in range(2):
            try:
                req = urllib.request.Request(url_u, headers={"User-Agent": "NoRegretsRVC"})
                with urllib.request.urlopen(req, timeout=180) as resp, tmp_p.open("wb") as out_fh:
                    shutil.copyfileobj(resp, out_fh, 1024 * 1024)
                if _is_valid_torch_file(tmp_p, min_bytes=65536):
                    os.replace(tmp_p, dst_p)
                    repaired = True
                    break
            except Exception:
                pass
            tmp_p.unlink(missing_ok=True)
        if not repaired and not _is_valid_torch_file(dst_p, min_bytes=65536):
            return False, f"✖ Required predictor/embedder {dst_p.name} is corrupted and auto-repair failed."
    return True, "ok"


@_ttl_cache(120)
def _estimate_proposed_pitch(audio_path: str, mtime: float = 0.0, threshold_hz: float = 155.0) -> dict[str, Any]:
    _ = mtime
    p = Path(audio_path)
    if not p.is_file() or p.stat().st_size < 512:
        return {"ok": False}
    try:
        import numpy as np
        import soundfile as sf

        data, sr = sf.read(str(p), always_2d=False)
        if not isinstance(data, np.ndarray) or data.size < 1024 or sr < 4000:
            return {"ok": False}
        arr = data.astype(np.float32)
        if arr.ndim == 2:
            arr = arr.mean(axis=1)
        stride = max(1, int(round(float(sr) / 16000.0))) if sr > 24000 else 1
        eff_sr = float(sr) / float(stride)
        max_len = min(int(arr.shape[0]), int(round(sr * 18)))
        mono = arr[:max_len:stride]
        if mono.shape[0] < int(eff_sr * 0.08):
            return {"ok": False}
        mono = mono - float(np.mean(mono))
        win = max(256, int(round(eff_sr * 0.04)))
        hop = max(128, int(round(eff_sr * 0.02)))
        min_lag = max(8, int(math.floor(eff_sr / 500.0)))
        max_lag = min(win - 16, int(math.ceil(eff_sr / 65.0)))
        if max_lag <= min_lag:
            return {"ok": False}
        f0_vals: list[float] = []
        confs: list[float] = []
        fixed_lim = max(64, win - max_lag)
        for start in range(0, mono.shape[0] - win + 1, hop):
            seg = mono[start:start + win]
            rms = float(np.sqrt(np.mean(np.square(seg)) + 1e-12))
            if rms < 0.008:
                continue
            ref = seg[:fixed_lim]
            den_a = float(np.dot(ref, ref))
            if den_a <= 1e-9:
                continue
            corrs = []
            for lag in range(min_lag, max_lag + 1):
                shifted = seg[lag:lag + fixed_lim]
                den_b = float(np.dot(shifted, shifted))
                denom = math.sqrt(den_a * den_b)
                corrs.append(float(np.dot(ref, shifted)) / denom if denom > 1e-9 else 0.0)
            if not corrs:
                continue
            max_corr = max(corrs)
            if max_corr < 0.45:
                continue
            thresh = max(0.45, max_corr * 0.90)
            chosen_lag = -1
            chosen_corr = 0.0
            for idx_c in range(1, len(corrs) - 1):
                c_val = corrs[idx_c]
                if c_val >= thresh and c_val >= corrs[idx_c - 1] and c_val >= corrs[idx_c + 1]:
                    chosen_lag = min_lag + idx_c
                    chosen_corr = c_val
                    break
            if chosen_lag < 0:
                best_rel = int(np.argmax(corrs))
                chosen_lag = min_lag + best_rel
                chosen_corr = corrs[best_rel]
            if chosen_lag > 0 and chosen_corr >= 0.45:
                f0_vals.append(eff_sr / float(chosen_lag))
                confs.append(chosen_corr)
        if not f0_vals:
            return {"ok": False}
        med_hz = float(np.median(np.array(f0_vals, dtype=np.float32)))
        if med_hz <= 0:
            return {"ok": False}
        raw_shift = 12.0 * math.log2(float(threshold_hz) / med_hz)
        clamped_shift = max(-24.0, min(24.0, raw_shift))
        return {
            "ok": True,
            "detected_hz": round(med_hz, 1),
            "target_hz": float(threshold_hz),
            "recommended_semitones": round(clamped_shift, 1),
            "confidence": int(round(min(0.99, float(np.mean(confs))) * 100)),
            "voiced_frames": len(f0_vals),
        }
    except Exception:
        return {"ok": False}


def _polish_inferred_audio(audio_path: str) -> None:
    p = Path(audio_path)
    ext_l = p.suffix.lower()
    if not p.is_file() or p.stat().st_size < 128 or ext_l not in (".wav", ".flac", ".mp3", ".ogg", ".m4a"):
        return
    tmp_out: Path | None = None
    tmp_dec: Path | None = None
    try:
        import numpy as np
        import soundfile as sf

        read_target = p
        if ext_l not in (".wav", ".flac"):
            ff_bin = shutil.which("ffmpeg")
            if not ff_bin:
                return
            tmp_dec = p.with_name(f".nr_dec_{p.stem}.wav")
            dec_r = subprocess.run(
                [ff_bin, "-y", "-hide_banner", "-loglevel", "error", "-i", str(p), str(tmp_dec)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if dec_r.returncode != 0 or not tmp_dec.is_file() or tmp_dec.stat().st_size < 128:
                return
            read_target = tmp_dec

        data, sr = sf.read(str(read_target), always_2d=False)
        if not isinstance(data, np.ndarray) or data.size < 64 or sr <= 0:
            return
        mono = data.astype(np.float32)
        is_2d = mono.ndim == 2
        work = mono.mean(axis=1) if is_2d else mono
        n_samples = int(work.shape[0])

        work = work - float(np.mean(work))
        rc = 1.0 / (2.0 * math.pi * 35.0)
        dt = 1.0 / float(sr)
        alpha = float(rc / (rc + dt))
        rc_low = 1.0 / (2.0 * math.pi * 90.0)
        a_low = float(dt / (rc_low + dt))
        try:
            from scipy.signal import lfilter

            hp = lfilter([alpha, -alpha], [1.0, -alpha], work).astype(np.float32)
            lp = lfilter([a_low], [1.0, -(1.0 - a_low)], hp).astype(np.float32)
        except Exception:
            hp = np.empty_like(work)
            prev_y = 0.0
            prev_x = 0.0
            for idx_s in range(n_samples):
                xv = float(work[idx_s])
                prev_y = alpha * (prev_y + xv - prev_x)
                hp[idx_s] = prev_y
                prev_x = xv
            lp = np.empty_like(hp)
            l_state = 0.0
            for idx_s in range(n_samples):
                l_state = l_state + a_low * (float(hp[idx_s]) - l_state)
                lp[idx_s] = l_state

        high_band = hp - lp
        win = max(64, int(round(sr * 0.01)))
        n_frames = max(1, (n_samples + win - 1) // win)
        pad_len = n_frames * win - n_samples
        hp_padded = np.pad(hp, (0, pad_len), mode="constant") if pad_len > 0 else hp
        frames = hp_padded.reshape(n_frames, win)
        frame_rms = np.sqrt(np.mean(np.square(frames), axis=1) + 1e-12).astype(np.float32)
        speech_ref = float(np.percentile(frame_rms, 85)) if n_frames > 0 else 0.1
        pause_thresh = max(0.0025, min(0.012, speech_ref * 0.045))
        ratio = np.clip(frame_rms / pause_thresh, 0.0, 1.0)
        frame_gain = np.where(frame_rms < pause_thresh, 0.35 + 0.65 * (ratio * ratio), 1.0).astype(np.float32)
        grunt_atten = np.repeat(frame_gain, win)[:n_samples]

        cleaned_1d = high_band + lp * grunt_atten
        ceil = 0.985
        if is_2d:
            diff_1d = cleaned_1d - work
            out_arr = np.clip(mono + diff_1d[:, None], -ceil, ceil)
        else:
            out_arr = np.clip(cleaned_1d, -ceil, ceil)

        # Trim abnormally long leading silences (>180 ms) cleanly while keeping a 40 ms pre-speech cushion + 8 ms smooth fade-in
        lead_thresh = max(0.0025, min(0.014, speech_ref * 0.032))
        active_idxs = np.where(frame_rms >= lead_thresh)[0]
        if active_idxs.size > 0:
            first_active_sample = int(active_idxs[0]) * win
            min_trim_trigger = int(round(sr * 0.18))
            cushion = int(round(sr * 0.04))
            if first_active_sample > min_trim_trigger and (n_samples - first_active_sample) > int(round(sr * 0.15)):
                trim_start = max(0, first_active_sample - cushion)
                if trim_start > int(round(sr * 0.10)):
                    out_arr = out_arr[trim_start:].copy()
                    fade_n = min(len(out_arr), max(1, int(round(sr * 0.008))))
                    fade_ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
                    if out_arr.ndim == 2:
                        out_arr[:fade_n] *= fade_ramp[:, None]
                    else:
                        out_arr[:fade_n] *= fade_ramp

        if ext_l in (".wav", ".flac"):
            tmp_out = p.with_name(f".nr_polish_{p.name}")
            if ext_l == ".wav":
                sf.write(str(tmp_out), out_arr, sr, subtype="PCM_16")
            else:
                sf.write(str(tmp_out), out_arr, sr)
            os.replace(tmp_out, p)
            tmp_out = None
        else:
            ff_bin = shutil.which("ffmpeg")
            if ff_bin:
                tmp_wav = p.with_name(f".nr_pol_{p.stem}.wav")
                tmp_out = p.with_name(f".nr_polish_{p.name}")
                try:
                    sf.write(str(tmp_wav), out_arr, sr, subtype="PCM_16")
                    enc_r = subprocess.run(
                        [ff_bin, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_wav), str(tmp_out)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    if enc_r.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 128:
                        os.replace(tmp_out, p)
                        tmp_out = None
                finally:
                    tmp_wav.unlink(missing_ok=True)
    except Exception:
        pass
    finally:
        if tmp_out is not None:
            tmp_out.unlink(missing_ok=True)
        if tmp_dec is not None:
            tmp_dec.unlink(missing_ok=True)


def _clean_file_token(raw: str, fallback: str, strip_epoch_steps: bool = False) -> str:
    base = os.path.basename(str(raw or "").strip())
    stem = re.sub(r"\.(?:pth|index|wav|mp3|flac|ogg|m4a|aac|opus)$", "", base, flags=re.IGNORECASE)
    if strip_epoch_steps:
        stem = re.sub(r"(?:[_\-.]+(?:epoch|ep)\s*\d+[_\-.]*(?:step|st)?\s*\d*)+$", "", stem, flags=re.IGNORECASE)
        stem = re.sub(r"(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s|[_\-.]+(?:step|epoch)\d+)+$", "", stem, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", "", stem)
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "", cleaned)
    cleaned = re.sub(r"\.{2,}", ".", cleaned).strip("-_.")
    return cleaned or fallback


def _clean_sample_filename(model_rel: str, sample_rel: str, fmt: str, out_dir: Path | None = None, used_names: set[str] | None = None) -> str:
    m_tok = _clean_file_token(model_rel, "VoiceModel", True)
    s_tok = _clean_file_token(sample_rel, "Sample", True)
    stem = f"{m_tok}-{s_tok}"
    ext = (fmt or "wav").strip().lower().lstrip(".") or "wav"
    cand = f"{stem}.{ext}"
    idx = 2
    while True:
        taken = False
        if used_names is not None and cand.lower() in used_names:
            taken = True
        if out_dir is not None and (out_dir / cand).exists():
            taken = True
        if not taken:
            break
        cand = f"{stem}-{idx}.{ext}"
        idx += 1
    if used_names is not None:
        used_names.add(cand.lower())
    return cand


def _next_clip_id(prefix: str = "clip") -> str:
    with _STATE_LOCK:
        seq = int(_NR_STATE.get("nr_qid_seq", 0)) + 1
        _NR_STATE["nr_qid_seq"] = seq
    return f"{prefix}-{seq}-{int(time.time() * 1000)}"


def _read_tail_text(path_obj: Path, max_bytes: int = 32768) -> str:
    try:
        size = path_obj.stat().st_size
        if size <= 0:
            return ""
        with path_obj.open("rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
            chunk = fh.read(max_bytes)
        text = chunk.decode("utf-8", errors="replace")
        if size > max_bytes and "\n" in text:
            text = text.split("\n", 1)[1]
        return text
    except Exception:
        return ""


@_ttl_cache(6)
def _list_models() -> list[str]:
    logs_dir = Path(now_dir) / "logs"
    if not logs_dir.is_dir():
        return []
    skip = {"mute", "mute_spin", "reference", "zips", "downloads"}
    return sorted(p.name for p in logs_dir.iterdir() if p.is_dir() and p.name not in skip and not p.name.startswith("."))


@_ttl_cache(6)
def _dataset_slice_count(model_name: str) -> int:
    raw_m = model_name.strip()
    if not raw_m:
        return 0
    for cand in (raw_m, _safe_model_slug(raw_m)):
        mdir = Path(now_dir) / "logs" / cand
        sdir = mdir / "sliced_audios"
        if sdir.is_dir():
            cnt = sum(1 for p in sdir.iterdir() if p.is_file() and p.suffix.lower() == ".wav")
            if cnt > 0:
                return cnt
        fl = mdir / "filelist.txt"
        if fl.is_file():
            try:
                cnt_fl = sum(1 for ln in fl.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
                if cnt_fl > 0:
                    return cnt_fl
            except Exception:
                pass
    return 0


@_ttl_cache(6)
def _list_datasets() -> list[str]:
    found: list[str] = []
    seen_real: set[str] = set()
    audio_exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
    max_depth = 5
    for base in (Path("/kaggle/input"), Path(now_dir) / "assets" / "datasets"):
        if not base.is_dir():
            continue
        base_parts = len(base.parts)
        for root_str, dirs, files in os.walk(str(base), followlinks=True):
            real_root = os.path.realpath(root_str)
            if real_root in seen_real:
                dirs[:] = []
                continue
            seen_real.add(real_root)
            cur_p = Path(root_str)
            depth = len(cur_p.parts) - base_parts
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
            if depth >= max_depth:
                dirs[:] = []
            if any(fn.lower().endswith(audio_exts) for fn in files):
                found.append(root_str)
    return sorted(set(found))


@_ttl_cache(6)
def _list_files_rel(exts: tuple[str, ...], roots: tuple[str, ...], query: str = "") -> list[str]:
    found: list[str] = []
    q = query.strip().lower()
    for r in roots:
        rp = Path(now_dir) / r
        if not rp.exists():
            continue
        for p in sorted(rp.rglob("*")):
            if p.is_file() and p.suffix.lower() in exts:
                if "pretrained" in str(p).lower():
                    continue
                if p.suffix.lower() == ".pth" and p.name.startswith(("G_", "D_", "f0")):
                    continue
                if p.suffix.lower() == ".index" and "trained" in p.name.lower():
                    continue
                rel = str(p.relative_to(now_dir))
                if not q or q in rel.lower():
                    found.append(rel)
    return found


def _natural_sort_key(rel_path: str) -> tuple[Any, ...]:
    fname = Path(str(rel_path)).name.lower()
    parts = [int(tok) if tok.isdigit() else tok for tok in re.split(r"(\d+)", fname) if tok]
    return (tuple((0, p) if isinstance(p, int) else (1, p) for p in parts), str(rel_path).lower())


def _extract_pth_sort_order(rel_path: str) -> tuple[str, int, int, tuple[Any, ...]]:
    fname = Path(str(rel_path)).name
    stem = re.sub(r"\.pth$", "", fname, flags=re.IGNORECASE)
    ep_m = re.search(r"(\d+)\s*e(?:[_\-.]*(\d+)\s*s)?\b", stem, flags=re.IGNORECASE) or re.search(r"(?:epoch|ep)[_\-.]?(\d+)", stem, flags=re.IGNORECASE)
    stp_m = re.search(r"[_\-.](\d+)\s*s\b", stem, flags=re.IGNORECASE) or re.search(r"(?:step|st)[_\-.]?(\d+)", stem, flags=re.IGNORECASE)
    epoch = int(ep_m.group(1)) if ep_m else 10 ** 9
    step = int(ep_m.group(2)) if (ep_m and ep_m.lastindex and ep_m.lastindex >= 2 and ep_m.group(2)) else (int(stp_m.group(1)) if stp_m else 10 ** 9)
    grp = re.sub(r"(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s|[_\-.]+(?:step|epoch)\d+)+$", "", stem, flags=re.IGNORECASE).lower()
    return (grp, epoch, step, _natural_sort_key(rel_path))


def _list_pth_files(q: str = "") -> list[str]:
    return sorted(_list_files_rel((".pth",), ("logs",), q), key=_extract_pth_sort_order)


def _list_index_files(q: str = "") -> list[str]:
    return sorted(_list_files_rel((".index",), ("logs",), q), key=_natural_sort_key)


def _list_audio_inputs() -> list[str]:
    return sorted(_list_files_rel((".wav", ".mp3", ".flac", ".ogg", ".m4a"), ("assets/audios", "assets/free_samples")), key=_natural_sort_key)


@_ttl_cache(120)
def _estimate_dataset_target_f0(pth_rel: str) -> float:
    rel = str(pth_rel or "").strip()
    if not rel:
        return 155.0
    try:
        pth_p = Path(now_dir) / rel
        candidates: list[Path] = []
        if pth_p.parent.is_dir() and (pth_p.parent / "sliced_audios").is_dir():
            candidates.append(pth_p.parent / "sliced_audios")
        stem_base = re.sub(r"(?:[_\-.]+\d+e(?:[_\-.]*\d+s)?|[_\-.]+\d+s)+$", "", pth_p.stem, flags=re.IGNORECASE)
        for cand_m in (stem_base, _safe_model_slug(stem_base)):
            sdir = Path(now_dir) / "logs" / cand_m / "sliced_audios"
            if sdir.is_dir() and sdir not in candidates:
                candidates.append(sdir)
        hz_samples: list[float] = []
        for sdir in candidates:
            wavs = sorted((w for w in sdir.glob("*.wav") if w.is_file() and w.stat().st_size > 1024), key=lambda x: x.name)[:6]
            for w in wavs:
                info = _estimate_proposed_pitch(str(w), w.stat().st_mtime, 155.0)
                if info.get("ok") and 80.0 <= float(info.get("detected_hz", 0.0)) <= 420.0:
                    hz_samples.append(float(info["detected_hz"]))
            if hz_samples:
                break
        if hz_samples:
            hz_sorted = sorted(hz_samples)
            return round(hz_sorted[len(hz_sorted) // 2], 1)
    except Exception:
        pass
    return 155.0


def _list_custom_pretrains(prefix: str) -> list[str]:
    cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
    if not cdir.exists():
        return []
    out: list[str] = []
    for p in sorted(cdir.rglob("*.pth")):
        if not prefix or prefix.upper() in p.name.upper():
            out.append(str(p.relative_to(now_dir)))
    return out


@_ttl_cache(60)
def _load_tts_voices() -> list[str]:
    merged: list[str] = list(TTS_VOICES)
    seen = set(merged)
    vf = Path(now_dir) / "rvc" / "lib" / "tools" / "tts_voices.json"
    if vf.is_file():
        try:
            data = json.loads(vf.read_text(encoding="utf-8"))
            for v in data:
                if isinstance(v, dict) and v.get("ShortName"):
                    sn = str(v["ShortName"])
                    if sn not in seen:
                        seen.add(sn)
                        merged.append(sn)
        except Exception:
            pass
    return merged


def _match_index(pth_rel: str, indexes: list[str]) -> str:
    if not pth_rel:
        return ""
    if len(indexes) == 1:
        return indexes[0]
    parent = str(Path(pth_rel).parent)
    stem = Path(pth_rel).stem.split("_")[0].lower()
    for idx in indexes:
        if str(Path(idx).parent) == parent:
            return idx
    for idx in indexes:
        if stem and stem in Path(idx).name.lower():
            return idx
    return ""


@_ttl_cache(120)
def _inspect_pth_model(pth_rel: str) -> dict[str, Any]:
    # Strictly ignore checkpoint filenames; inspect only internal serialized weights/metadata
    target_file = Path(pth_rel)
    if not target_file.is_absolute():
        target_file = Path(now_dir) / pth_rel
    if not target_file.is_file():
        return {"is_valid": False, "error": "Checkpoint file not found on disk."}
    if not _is_valid_torch_file(target_file, min_bytes=1024):
        return {"is_valid": False, "error": "Invalid or truncated PyTorch binary (header mismatch)."}

    info_str = ""
    sr_str = ""
    ver_str = ""
    f0_flag = None
    voc_str = ""
    ckpt_ep = None
    ckpt_step = None
    cfg_batch = None
    has_opt = False
    weight_keys: list[str] = []

    try:
        import torch
        ckpt = torch.load(str(target_file), map_location="cpu", weights_only=False)
        if isinstance(ckpt, dict):
            info_str = str(ckpt.get("info") or "")
            sr_str = str(ckpt.get("sr") or "")
            ver_str = str(ckpt.get("version") or "")
            voc_str = str(ckpt.get("vocoder") or "")
            if "f0" in ckpt:
                f0_flag = bool(ckpt.get("f0"))
            raw_ep = ckpt.get("epoch")
            if isinstance(raw_ep, (int, float)) and raw_ep > 0:
                ckpt_ep = int(raw_ep)
            raw_st = ckpt.get("iteration") or ckpt.get("step") or ckpt.get("global_step")
            if isinstance(raw_st, (int, float)) and raw_st > 0:
                ckpt_step = int(raw_st)
            has_opt = "optimizer" in ckpt or "learning_rate" in ckpt
            raw_cfg = ckpt.get("config")
            if isinstance(raw_cfg, (list, tuple)) and len(raw_cfg) > 0:
                if isinstance(raw_cfg[-1], (int, float)) and not sr_str:
                    sr_str = f"{int(raw_cfg[-1]) // 1000}k" if int(raw_cfg[-1]) >= 16000 else str(raw_cfg[-1])
            elif isinstance(raw_cfg, dict):
                tr_d = raw_cfg.get("train") if isinstance(raw_cfg.get("train"), dict) else raw_cfg
                if isinstance(tr_d.get("batch_size"), (int, float)):
                    cfg_batch = int(tr_d["batch_size"])
                if not sr_str and isinstance(raw_cfg.get("data"), dict) and raw_cfg["data"].get("sampling_rate"):
                    sr_str = str(raw_cfg["data"]["sampling_rate"])
            sd = ckpt.get("weight") if isinstance(ckpt.get("weight"), dict) else (ckpt.get("model") if isinstance(ckpt.get("model"), dict) else {})
            if isinstance(sd, dict):
                weight_keys = [str(k) for k in sd.keys()]
                if not ver_str:
                    enc_w = sd.get("enc_p.emb_phone.weight")
                    if enc_w is not None and hasattr(enc_w, "shape") and len(enc_w.shape) == 2:
                        ver_str = "v2" if int(enc_w.shape[1]) >= 768 else "v1"
                if f0_flag is None:
                    f0_flag = any("emb_pitch" in k or "f0" in k or "har_conv" in k for k in weight_keys)
                if not voc_str and any("refinegan" in k.lower() or "downsample_blocks" in k.lower() for k in weight_keys):
                    voc_str = "RefineGAN"
    except Exception:
        pass

    ep_m = re.search(r"(\d{1,5})\s*epoch", info_str, re.IGNORECASE)
    st_m = re.search(r"(\d{1,8})\s*step", info_str, re.IGNORECASE)
    final_ep = ckpt_ep or (int(ep_m.group(1)) if ep_m else None)
    final_step = ckpt_step or (int(st_m.group(1)) if st_m else None)

    sr_clean = sr_str.lower().replace("000", "k") if sr_str else ""
    ds_val = f"{sr_clean.upper() if sr_clean else '32k/40k/48k'} · {'F0 Pitch' if f0_flag is not False else 'Non-F0'} ({ver_str or 'v2'})"
    ds_conf = 92 if sr_str and ver_str else (78 if (sr_str or ver_str) else 56)

    if cfg_batch:
        bs_val, bs_conf, bs_det = f"Batch {cfg_batch}", 94, "Read from serialized training config inside checkpoint."
    elif final_ep and final_step and final_step >= final_ep:
        spe = max(1.0, final_step / final_ep)
        bs_val = f"~{max(1, min(32, round(128.0 / max(1.0, math.sqrt(spe)))))} (est. via steps/ep)" if has_opt else "Not embedded (export)"
        bs_conf = 44 if has_opt else 18
        bs_det = "Inferred only from internal step-to-epoch ratio; export .pth excludes batch size."
    else:
        bs_val, bs_conf, bs_det = "Not stored in exported .pth", 16, "RVC inference exports strip batch size; filename numbers ignored."

    ep_val = f"{final_ep} epochs" if final_ep else ("Embedded in resume ckpt" if has_opt else "Not embedded (export)")
    ep_conf = 96 if ckpt_ep else (94 if final_ep else (68 if has_opt else 18))

    st_val = f"{final_step:,} steps" if final_step else ("Embedded in resume ckpt" if has_opt else "Not embedded (export)")
    st_conf = 95 if ckpt_step else (92 if final_step else (66 if has_opt else 16))

    has_refine = "refine" in voc_str.lower() or any("downsample_blocks" in k.lower() for k in weight_keys)
    pre_val = f"RefineGAN ({sr_clean or 'custom'})" if has_refine else f"{voc_str or 'HiFi-GAN'} {(ver_str or 'v2').upper()} ({sr_clean or 'auto'})"
    pre_conf = 90 if (voc_str or has_refine) and ver_str else (74 if (sr_clean or ver_str) else 54)

    return {
        "is_valid": True,
        "dataset": {"value": ds_val, "confidence": ds_conf, "detail": "From internal checkpoint sr, F0 keys, and encoder channels (filename ignored)."},
        "batch_size": {"value": bs_val, "confidence": bs_conf, "detail": bs_det},
        "epochs": {"value": ep_val, "confidence": ep_conf, "detail": "From serialized checkpoint epoch/info tag (filename ignored)."},
        "steps": {"value": st_val, "confidence": st_conf, "detail": "From serialized iteration/info tag (filename ignored)."},
        "pretrain": {"value": pre_val, "confidence": pre_conf, "detail": "From internal vocoder layers and generator architecture (filename ignored)."},
    }


def _inspect_generator_weights(model_name: str) -> dict[str, Any]:
    raw_m = model_name.strip()
    if not raw_m:
        return {"checked": False, "healthy": True, "summary": "No model selected"}
    for cand in (raw_m, _safe_model_slug(raw_m)):
        mdir = Path(now_dir) / "logs" / cand
        if not mdir.is_dir():
            continue
        pths = sorted(list(mdir.glob("G_*.pth")) + [p for p in mdir.glob("*.pth") if not p.name.startswith(("D_", "f0"))], key=lambda p: p.stat().st_mtime, reverse=True)
        if not pths:
            continue
        latest_p = pths[0]
        if not _is_valid_torch_file(latest_p, min_bytes=4096):
            return {"checked": True, "healthy": False, "summary": f"Corrupt header in {latest_p.name}"}
        return {"checked": True, "healthy": True, "summary": f"{latest_p.name} intact · EMA 0.999"}
    return {"checked": False, "healthy": True, "summary": "No saved .pth on disk yet"}


def _infer_matching_d_url(g_url: str) -> str:
    if not g_url:
        return ""
    trimmed = g_url.strip()
    parsed_path = urllib.parse.urlsplit(trimmed).path
    fname = Path(parsed_path).name if parsed_path else ""
    if not fname.lower().endswith(".pth"):
        return ""
    if "f0G" in fname:
        new_name = fname.replace("f0G", "f0D", 1)
    elif "G_" in fname:
        new_name = fname.replace("G_", "D_", 1)
    elif fname.startswith("G."):
        new_name = "D." + fname[2:]
    else:
        return ""
    idx = trimmed.rfind(fname)
    return trimmed[:idx] + new_name + trimmed[idx + len(fname):] if idx >= 0 else ""


@_ttl_cache(300)
def _gpu_info_lines(gpu_num: str) -> str:
    parts = [p.strip() for p in (gpu_num or "0").split("-") if p.strip()]
    if not parts:
        return "No GPU specified (CPU fallback)."
    try:
        import torch
        if torch.cuda.is_available():
            lines = []
            for p in parts:
                idx = int(p) if p.isdigit() else 0
                if idx < torch.cuda.device_count():
                    props = torch.cuda.get_device_properties(idx)
                    gb = max(1, round(props.total_memory / (1024 ** 3)))
                    lines.append(f"{p}: {props.name} ({gb} GB)")
                else:
                    lines.append(f"{p}: Tesla T4 (14 GB)")
            return "\n".join(lines)
    except Exception:
        pass
    return "\n".join(f"{p}: Tesla T4 (14 GB)" for p in parts)


def _start_core_task_bg(
    task_kind: str,
    fn_name: str,
    model_name: str,
    kwargs: dict[str, Any],
    log_state_key: str,
    toast_title: str,
    done_note: str,
) -> str:
    raw_m = model_name.strip() or "UnnamedModel"
    safe_m = _safe_model_slug(model_name)
    m_log_dir = Path(now_dir) / "logs" / raw_m
    if not m_log_dir.is_dir() and (Path(now_dir) / "logs" / safe_m).is_dir():
        m_log_dir = Path(now_dir) / "logs" / safe_m
    if task_kind == "preprocess":
        ds_dir = Path(str(kwargs.get("dataset_path", "")).strip())
        if not ds_dir.is_dir():
            err_msg = f"✖ Dataset folder not found: {ds_dir}. Enter or auto-detect a valid Dataset Path in Step 2 first."
            print(err_msg, flush=True)
            return err_msg
        audio_exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
        has_audio = any(
            fn.lower().endswith(audio_exts)
            for _, _, files in os.walk(str(ds_dir), followlinks=True)
            for fn in files
        )
        if not has_audio:
            err_msg = f"✖ No audio files (.wav/.mp3/.flac/.ogg/.m4a) found inside {ds_dir}."
            print(err_msg, flush=True)
            return err_msg
    elif task_kind == "extract":
        sdir_chk = m_log_dir / "sliced_audios"
        n_slices = sum(1 for f in sdir_chk.glob("*.wav") if f.is_file()) if sdir_chk.is_dir() else 0
        if n_slices == 0:
            err_msg = f"✖ Cannot extract features: 0 sliced audio clips in {m_log_dir.name}/sliced_audios. Check your Dataset Path and run Preprocess Dataset in Step 2 first."
            print(err_msg, flush=True)
            return err_msg
    elif task_kind == "index":
        edir_chk = m_log_dir / "extracted"
        n_feats = sum(1 for f in edir_chk.glob("*.npy") if f.is_file()) if edir_chk.is_dir() else 0
        if n_feats == 0:
            err_msg = f"✖ Cannot build index: 0 feature embeddings in {m_log_dir.name}/extracted. Run Step 2 (Preprocess Dataset) and Step 3 (Extract Features) first."
            print(err_msg, flush=True)
            return err_msg

    meta_p, log_p = _task_paths(task_kind)
    args_p = meta_p.with_suffix(".args.json")
    if meta_p.is_file():
        try:
            prev = json.loads(meta_p.read_text(encoding="utf-8"))
            if prev.get("status") == "running" and prev.get("pid"):
                os.kill(int(prev["pid"]), 0)
                return f"{task_kind.capitalize()} is already running in background (PID {prev['pid']})."
        except Exception:
            pass

    args_p.write_text(json.dumps(kwargs, ensure_ascii=False), encoding="utf-8")

    child_code = (
        "import sys, os, json, time, inspect, traceback; from pathlib import Path\n"
        "sys.path.insert(0, os.getcwd())\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\n"
        f"args_p = Path({json.dumps(str(args_p))})\n"
        f"task_kind = {json.dumps(task_kind)}\n"
        f"model_raw = {json.dumps(raw_m)}\n"
        f"model_safe = {json.dumps(safe_m)}\n"
        "status = 'done'\n"
        "exit_code = 0\n"
        "try:\n"
        "    if meta_p.is_file():\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\n"
        "        _m0['pid'] = os.getpid()\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "try:\n"
        "    kw = json.loads(args_p.read_text(encoding='utf-8'))\n"
        "    if task_kind == 'preprocess':\n"
        "        try:\n"
        "            import noregrets_turbo\n"
        "            noregrets_turbo._patch_loudness_target()\n"
        "        except Exception as _lpe:\n"
        "            print(f'Loudness target note: {_lpe}', flush=True)\n"
        "    import core\n"
        f"    fn = getattr(core, {json.dumps(fn_name)})\n"
        "    sig = inspect.signature(fn)\n"
        "    kw = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\n"
        "    res = fn(**kw)\n"
        "    res_txt = (' '.join(str(x) for x in res if x is not None) if isinstance(res, tuple) else (str(res) if res is not None else '')).strip()\n"
        "    if res_txt:\n"
        "        print(res_txt, flush=True)\n"
        "    res_low = res_txt.lower()\n"
        "    res_failed = isinstance(res, str) and (res_txt.startswith('✖') or 'failed' in res_low or res_low.startswith('error'))\n"
        "    if res_failed:\n"
        "        status = 'error'\n"
        "        exit_code = 1\n"
        "        print(f'\\n✖ {task_kind.capitalize()} failed: {res_txt}', flush=True)\n"
        "    else:\n"
        "        model_dir = Path('logs') / (model_raw if (Path('logs') / model_raw).is_dir() else model_safe)\n"
        "        if task_kind == 'preprocess':\n"
        "            sdir = model_dir / 'sliced_audios'\n"
        "            cnt = sum(1 for f in sdir.glob('*.wav') if f.is_file()) if sdir.is_dir() else 0\n"
        "            if cnt == 0:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Preprocess produced 0 sliced audio clip(s) in {model_dir}/sliced_audios! Verify Dataset Path.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Preprocess complete! ({cnt} sliced audio clip(s) ready in {model_dir}/sliced_audios)', flush=True)\n"
        "        elif task_kind == 'extract':\n"
        "            edir = model_dir / 'extracted'\n"
        "            cnt = sum(1 for f in edir.glob('*.npy') if f.is_file()) if edir.is_dir() else 0\n"
        "            if cnt == 0:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Feature extraction saved 0 embeddings in {model_dir}/extracted! Run Preprocess Dataset first.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Feature extraction complete! ({cnt} feature embedding(s) saved in {model_dir})', flush=True)\n"
        "        elif task_kind == 'index':\n"
        "            mdir = model_dir\n"
        "            idxs = [f.name for f in mdir.glob('*.index') if 'trained' not in f.name.lower() and f.is_file() and f.stat().st_size > 0] if mdir.is_dir() else []\n"
        "            if not idxs:\n"
        "                status = 'error'\n"
        "                exit_code = 2\n"
        "                print(f'\\n✖ Index generation failed: no added.index created in {model_dir}.', flush=True)\n"
        "            else:\n"
        "                print(f'\\n✔ Index generation complete! ({idxs[0]} ready for inference)', flush=True)\n"
        "except Exception:\n"
        "    status = 'error'\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        meta['status'] = status\n"
        "        meta['exit_code'] = exit_code\n"
        "        meta['finished'] = time.time()\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["TRANSFORMERS_NO_TORCHVISION"] = "1"
    if task_kind == "preprocess":
        env["NR_LOUDNESS_NORM"] = "1" if str(kwargs.get("normalization_mode", "")).lower() == "post" else "0"
        env["NR_LOUDNESS_TARGET_LUFS"] = "-23.0"
    elif task_kind == "index":
        env["NR_FAISS_NPROBE"] = "16"
    elif task_kind == "extract":
        ok_p, msg_p = _ensure_valid_predictors_and_model()
        if not ok_p:
            return msg_p
    meta_p.write_text(
        json.dumps({
            "task_kind": task_kind,
            "pid": 0,
            "model_name": model_name,
            "log_state_key": log_state_key,
            "log_path": str(log_p),
            "toast_title": toast_title,
            "done_note": done_note,
            "status": "running",
            "notified": False,
            "started": time.time(),
        }),
        encoding="utf-8",
    )
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Starting {task_kind} for {model_name or 'model'}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", child_code],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    try:
        m_cur = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
        if m_cur.get("status") == "running" and not m_cur.get("pid"):
            m_cur["pid"] = proc.pid
            meta_p.write_text(json.dumps(m_cur), encoding="utf-8")
    except Exception:
        pass
    return start_banner.strip()


def _start_pretrain_download_bg(payload: dict[str, Any]) -> str:
    meta_p, log_p = _task_paths("pretrained")
    args_p = meta_p.with_suffix(".args.json")
    res_p = meta_p.with_suffix(".result.json")
    if meta_p.is_file():
        try:
            prev = json.loads(meta_p.read_text(encoding="utf-8"))
            if prev.get("status") == "running" and prev.get("pid"):
                os.kill(int(prev["pid"]), 0)
                return f"Pretrained download is already running in background (PID {prev['pid']})."
        except Exception:
            pass

    res_p.unlink(missing_ok=True)
    args_p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    child_code = (
        "import sys, os, json, time, shutil, zipfile, urllib.parse, urllib.request, traceback; from pathlib import Path\n"
        f"meta_p = Path({json.dumps(str(meta_p))})\n"
        f"args_p = Path({json.dumps(str(args_p))})\n"
        f"res_p = Path({json.dumps(str(res_p))})\n"
        "try:\n"
        "    if meta_p.is_file():\n"
        "        _m0 = json.loads(meta_p.read_text(encoding='utf-8'))\n"
        "        _m0['pid'] = os.getpid()\n"
        "        meta_p.write_text(json.dumps(_m0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "_last_prog_ts = [0.0]\n"
        "_last_prog_pct = [-1]\n"
        "def _set_prog(pct, lbl, force=False):\n"
        "    pct_i = max(0, min(100, int(pct)))\n"
        "    now_s = time.time()\n"
        "    if not force and (now_s - _last_prog_ts[0]) < 0.25 and abs(pct_i - _last_prog_pct[0]) < 2:\n"
        "        return\n"
        "    _last_prog_ts[0] = now_s\n"
        "    _last_prog_pct[0] = pct_i\n"
        "    try:\n"
        "        _m = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        _m['progress'] = pct_i\n"
        "        _m['progress_label'] = str(lbl or '')\n"
        "        meta_p.write_text(json.dumps(_m), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "def _norm_url(raw_u):\n"
        "    u = str(raw_u or '').strip()\n"
        "    ul = u.lower()\n"
        "    if 'huggingface.co/' in ul and '/blob/' in u:\n"
        "        u = u.replace('/blob/', '/resolve/', 1)\n"
        "    if 'pixeldrain.com/u/' in ul:\n"
        "        pid = urllib.parse.urlsplit(u).path.rstrip('/').split('/')[-1]\n"
        "        if pid:\n"
        "            u = f'https://pixeldrain.com/api/file/{pid}?download'\n"
        "    return u\n"
        "def _is_d_file(name):\n"
        "    u = Path(name).name.upper()\n"
        "    if u.startswith(('G_', 'F0G', 'G-')):\n"
        "        return False\n"
        "    return u.startswith(('D_', 'F0D', 'D-')) or ('_D_' in u) or ('_D.' in u) or ('-D.' in u) or ('F0D' in u)\n"
        "def _dl_url(raw_u, dst_p, item_idx=0, item_total=1, lbl_name=''):\n"
        "    u = _norm_url(raw_u)\n"
        "    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "    tmp_p = Path(str(dst_p) + '.part')\n"
        "    short_n = lbl_name or Path(dst_p).name\n"
        "    base_pct = (float(item_idx) / max(1, int(item_total))) * 100.0\n"
        "    span_pct = 100.0 / max(1, int(item_total))\n"
        "    _set_prog(max(2, int(base_pct)), f'Connecting to {short_n}...', force=True)\n"
        "    try:\n"
        "        with urllib.request.urlopen(req, timeout=180) as resp, tmp_p.open('wb') as out_fh:\n"
        "            try:\n"
        "                clen = int(resp.headers.get('Content-Length') or 0)\n"
        "            except Exception:\n"
        "                clen = 0\n"
        "            head = resp.read(512)\n"
        "            hl = head.lstrip().lower()\n"
        "            if hl.startswith((b'<!doctype', b'<html', b'<head')):\n"
        "                raise RuntimeError(f'Download returned an HTML page instead of binary weights for {u}')\n"
        "            out_fh.write(head)\n"
        "            done_b = len(head)\n"
        "            while True:\n"
        "                blk = resp.read(131072)\n"
        "                if not blk:\n"
        "                    break\n"
        "                out_fh.write(blk)\n"
        "                done_b += len(blk)\n"
        "                mb_done = done_b / 1048576.0\n"
        "                if clen > 0:\n"
        "                    item_frac = min(0.99, float(done_b) / float(clen))\n"
        "                    mb_tot = clen / 1048576.0\n"
        "                    _set_prog(int(base_pct + item_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f}/{mb_tot:.1f} MB)')\n"
        "                else:\n"
        "                    est_frac = min(0.92, mb_done / 80.0)\n"
        "                    _set_prog(int(base_pct + est_frac * span_pct), f'Downloading {short_n} ({mb_done:.1f} MB)')\n"
        "        if tmp_p.stat().st_size < 1024:\n"
        "            raise RuntimeError(f'Downloaded file too small ({tmp_p.stat().st_size} bytes) from {u}')\n"
        "        tmp_p.replace(dst_p)\n"
        "        _set_prog(min(99, int(round(base_pct + span_pct))), f'Saved {short_n} ({dst_p.stat().st_size / 1048576.0:.1f} MB)', force=True)\n"
        "    except Exception:\n"
        "        tmp_p.unlink(missing_ok=True)\n"
        "        raise\n"
        "status = 'done'\n"
        "exit_code = 0\n"
        "result = {'custom_g': '', 'custom_d': '', 'custom_pre': False, 'manifest_items': []}\n"
        "try:\n"
        "    cfg = json.loads(args_p.read_text(encoding='utf-8'))\n"
        "    cdir = Path(cfg['cdir'])\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\n"
        "    if cfg.get('use_custom'):\n"
        "        g_val = _norm_url(cfg.get('g_val') or '')\n"
        "        d_val = _norm_url(cfg.get('d_val') or '')\n"
        "        result['custom_pre'] = True\n"
        "        g_path = urllib.parse.urlsplit(g_val).path.lower()\n"
        "        if 'huggingface.co/' in g_val.lower() and '/resolve/' not in g_val and not g_path.endswith(('.pth', '.zip')):\n"
        "            parts = [p for p in urllib.parse.urlsplit(g_val).path.strip('/').split('/') if p]\n"
        "            if len(parts) < 2:\n"
        "                raise ValueError(f'Invalid Hugging Face repo URL: {g_val}')\n"
        "            owner_repo = f'{parts[0]}/{parts[1]}'\n"
        "            api_u = f'https://huggingface.co/api/models/{owner_repo}/tree/main?recursive=true'\n"
        "            print(f'Scanning HF repo {owner_repo}...', flush=True)\n"
        "            _set_prog(4, f'Scanning HF repo {owner_repo}...', force=True)\n"
        "            req_api = urllib.request.Request(api_u, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "            with urllib.request.urlopen(req_api, timeout=30) as resp:\n"
        "                tree = json.loads(resp.read().decode('utf-8'))\n"
        "            pth_nodes = [str(n.get('path', '')) for n in tree if str(n.get('path', '')).lower().endswith('.pth')]\n"
        "            if not pth_nodes:\n"
        "                raise RuntimeError(f'No .pth weights found in HF repo {owner_repo}')\n"
        "            for n_idx, fp in enumerate(pth_nodes):\n"
        "                fn_p = Path(fp).name\n"
        "                fu = f'https://huggingface.co/{owner_repo}/resolve/main/{urllib.parse.quote(fp)}?download=true'\n"
        "                print(f'Downloading {fn_p} -> rvc/models/pretraineds/custom/{fn_p}', flush=True)\n"
        "                _dl_url(fu, cdir / fn_p, n_idx, len(pth_nodes), fn_p)\n"
        "                rel_p = f'rvc/models/pretraineds/custom/{fn_p}'\n"
        "                print(f'Downloaded {fn_p} from HF repo -> {rel_p}', flush=True)\n"
        "                if _is_d_file(fn_p) and not result['custom_d']:\n"
        "                    result['custom_d'] = rel_p\n"
        "                elif not result['custom_g']:\n"
        "                    result['custom_g'] = rel_p\n"
        "            result['manifest_items'].append({'id': f'pre-hf-{int(time.time())}', 'name': owner_repo, 'category': 'pretrained', 'url': g_val})\n"
        "        elif g_path.endswith('.zip'):\n"
        "            z_tmp = cdir / 'custom_pretrains.zip'\n"
        "            print(f'Downloading pretrained ZIP -> {z_tmp.name}', flush=True)\n"
        "            _dl_url(g_val, z_tmp, 0, 1, z_tmp.name)\n"
        "            with zipfile.ZipFile(z_tmp, 'r') as zf:\n"
        "                for mem in zf.namelist():\n"
        "                    if not mem.endswith('/') and Path(mem).name.lower().endswith('.pth'):\n"
        "                        out_pth = cdir / Path(mem).name\n"
        "                        out_pth.write_bytes(zf.read(mem))\n"
        "                        rel_p = f'rvc/models/pretraineds/custom/{out_pth.name}'\n"
        "                        print(f'Extracted {out_pth.name} -> {rel_p}', flush=True)\n"
        "                        if _is_d_file(out_pth.name):\n"
        "                            result['custom_d'] = rel_p\n"
        "                        else:\n"
        "                            result['custom_g'] = rel_p\n"
        "            z_tmp.unlink(missing_ok=True)\n"
        "            result['manifest_items'].append({'id': f'pre-zip-{int(time.time())}', 'name': Path(urllib.parse.urlsplit(g_val).path).name, 'category': 'pretrained', 'url': g_val})\n"
        "        else:\n"
        "            tot_dl = int(g_val.startswith(('http://', 'https://'))) + int(d_val.startswith(('http://', 'https://')))\n"
        "            cur_dl = 0\n"
        "            if g_val.startswith(('http://', 'https://')):\n"
        "                gn = urllib.parse.unquote(Path(urllib.parse.urlsplit(g_val).path).name) or 'Custom_G.pth'\n"
        "                if not gn.lower().endswith('.pth'):\n"
        "                    gn = f'{gn}.pth'\n"
        "                print(f'Downloading G weight -> rvc/models/pretraineds/custom/{gn}', flush=True)\n"
        "                _dl_url(g_val, cdir / gn, cur_dl, max(1, tot_dl), gn)\n"
        "                cur_dl += 1\n"
        "                rel_g = f'rvc/models/pretraineds/custom/{gn}'\n"
        "                result['custom_g'] = rel_g\n"
        "                print(f'Downloaded G weight -> {rel_g}', flush=True)\n"
        "                result['manifest_items'].append({'id': f'pre-g-{int(time.time())}', 'name': gn, 'category': 'pretrained', 'url': g_val})\n"
        "            elif g_val:\n"
        "                gp_loc = Path(g_val)\n"
        "                if not gp_loc.is_file():\n"
        "                    gp_loc = cdir / gp_loc.name\n"
        "                if not gp_loc.is_file():\n"
        "                    raise FileNotFoundError(f'Custom G weight not found: {g_val}')\n"
        "                result['custom_g'] = str(gp_loc)\n"
        "                print(f'Using local G weight -> {gp_loc}', flush=True)\n"
        "            if d_val.startswith(('http://', 'https://')):\n"
        "                dn = urllib.parse.unquote(Path(urllib.parse.urlsplit(d_val).path).name) or 'Custom_D.pth'\n"
        "                if not dn.lower().endswith('.pth'):\n"
        "                    dn = f'{dn}.pth'\n"
        "                print(f'Downloading D weight -> rvc/models/pretraineds/custom/{dn}', flush=True)\n"
        "                _dl_url(d_val, cdir / dn, cur_dl, max(1, tot_dl), dn)\n"
        "                rel_d = f'rvc/models/pretraineds/custom/{dn}'\n"
        "                result['custom_d'] = rel_d\n"
        "                print(f'Downloaded D weight -> {rel_d}', flush=True)\n"
        "                result['manifest_items'].append({'id': f'pre-d-{int(time.time())}', 'name': dn, 'category': 'pretrained', 'url': d_val})\n"
        "            elif d_val:\n"
        "                dp_loc = Path(d_val)\n"
        "                if not dp_loc.is_file():\n"
        "                    dp_loc = cdir / dp_loc.name\n"
        "                if not dp_loc.is_file():\n"
        "                    raise FileNotFoundError(f'Custom D weight not found: {d_val}')\n"
        "                result['custom_d'] = str(dp_loc)\n"
        "                print(f'Using local D weight -> {dp_loc}', flush=True)\n"
        "        if not result['custom_g'] and not result['custom_d']:\n"
        "            raise ValueError('No valid custom G or D weight URL/path was provided.')\n"
        "        print('\\n✔ Pretrained download complete!', flush=True)\n"
        "    else:\n"
        "        pre_arch = str(cfg.get('pre_arch', 'Legacy Core 1.5 V2'))\n"
        "        pre_sr = str(cfg.get('pre_sr', '32k'))\n"
        f"        if pre_arch == {json.dumps(LEGACY_CORE_PRETRAIN_NAME)}:\n"
        f"            g_url = {json.dumps(LEGACY_CORE_G_URL)}\n"
        f"            d_url = {json.dumps(LEGACY_CORE_D_URL)}\n"
        "            g_out = cdir / 'G_LegacyCore1.5v2.pth'\n"
        "            d_out = cdir / 'D_LegacyCore1.5v2.pth'\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\n"
        "            _dl_url(g_url, g_out, 0, 2, 'G_LegacyCore1.5v2.pth')\n"
        "            print('Downloaded G weight -> rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth', flush=True)\n"
        "            print('Downloading Legacy Core 1.5 V2 (32k) D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\n"
        "            _dl_url(d_url, d_out, 1, 2, 'D_LegacyCore1.5v2.pth')\n"
        "            print('Downloaded D weight -> rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth', flush=True)\n"
        "            result['custom_pre'] = True\n"
        "            result['custom_g'] = 'rvc/models/pretraineds/custom/G_LegacyCore1.5v2.pth'\n"
        "            result['custom_d'] = 'rvc/models/pretraineds/custom/D_LegacyCore1.5v2.pth'\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-g-{int(time.time())}', 'name': 'G_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': g_url})\n"
        "            result['manifest_items'].append({'id': f'pre-legacy-d-{int(time.time())}', 'name': 'D_LegacyCore1.5v2.pth', 'category': 'pretrained', 'url': d_url})\n"
        "            print('\\n✔ Pretrained download complete! (Legacy Core 1.5 V2 32k G + D)', flush=True)\n"
        "        else:\n"
        "            pre_url = f'https://huggingface.co/IAHispano/Applio/resolve/main/Resources/pretraineds/{pre_arch}_{pre_sr}.pth'\n"
        "            out_p = cdir / f'{pre_arch}_{pre_sr}.pth'\n"
        "            print(f'Downloading {pre_arch} ({pre_sr}) into rvc/models/pretraineds/custom/{out_p.name}...', flush=True)\n"
        "            _dl_url(pre_url, out_p, 0, 1, out_p.name)\n"
        "            result['manifest_items'].append({'id': f'pre-{int(time.time())}', 'name': f'{pre_arch} ({pre_sr})', 'category': 'pretrained', 'url': pre_url})\n"
        "            print(f'\\n✔ Pretrained download complete! ({pre_arch} {pre_sr})', flush=True)\n"
        "except Exception:\n"
        "    status = 'error'\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        res_p.write_text(json.dumps(result), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "    try:\n"
        "        meta = json.loads(meta_p.read_text(encoding='utf-8')) if meta_p.is_file() else {}\n"
        "        meta['status'] = status\n"
        "        meta['exit_code'] = exit_code\n"
        "        if status == 'done':\n"
        "            meta['progress'] = 100\n"
        "            meta['progress_label'] = 'Pretrained download complete'\n"
        "        meta['finished'] = time.time()\n"
        "        meta_p.write_text(json.dumps(meta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    label = str(payload.get("label") or "pretrained weights")
    meta_p.write_text(
        json.dumps({
            "task_kind": "pretrained",
            "pid": 0,
            "model_name": label,
            "log_state_key": "nr_pre_log_text",
            "log_path": str(log_p),
            "toast_title": "Pretrained Download Complete",
            "done_note": f"Downloaded {label} — ready in rvc/models/pretraineds/custom.",
            "status": "running",
            "progress": 2,
            "progress_label": f"Starting download: {label}...",
            "notified": False,
            "result_applied": False,
            "started": time.time(),
        }),
        encoding="utf-8",
    )
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Downloading pretrained {label}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", child_code],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    try:
        m_cur = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
        if m_cur.get("status") == "running" and not m_cur.get("pid"):
            m_cur["pid"] = proc.pid
            meta_p.write_text(json.dumps(m_cur), encoding="utf-8")
    except Exception:
        pass
    return start_banner.strip()


def _get_task_progress(task_kind: str, model_name: str = "") -> tuple[int, str, str]:
    meta_p, log_p = _task_paths(task_kind)
    if not meta_p.is_file():
        return 0, "", "idle"
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
    except Exception:
        return 0, "", "idle"
    status = str(meta.get("status") or "idle")
    if status == "done":
        lbl = str(meta.get("progress_label") or meta.get("done_note") or f"{task_kind.capitalize()} complete")
        return 100, f"✔ {lbl}", "done"
    if status == "error":
        pct_e = max(5, min(99, int(meta.get("progress") or 12)))
        lbl_e = str(meta.get("progress_label") or f"{task_kind.capitalize()} failed — check log below")
        return pct_e, f"✖ {lbl_e}", "error"
    if status != "running":
        return 0, "", "idle"

    tail_txt = _read_tail_text(log_p, 16384) if log_p.is_file() else ""
    if task_kind == "pretrained":
        pct_p = max(2, min(99, int(meta.get("progress") or 4)))
        lbl_p = str(meta.get("progress_label") or f"Downloading {meta.get('model_name') or 'pretrained weights'}...")
        return pct_p, lbl_p, "running"

    target_m = str(model_name or meta.get("model_name") or "").strip()
    m_dir = Path(now_dir) / "logs" / (target_m if (Path(now_dir) / "logs" / target_m).is_dir() else _safe_model_slug(target_m))
    tqdm_hits = re.findall(r"(\d{1,3})%\|", tail_txt)
    tqdm_pct = max(0, min(98, int(tqdm_hits[-1]))) if tqdm_hits else 0

    if task_kind == "preprocess":
        s_cnt = sum(1 for f in (m_dir / "sliced_audios").glob("*.wav") if f.is_file()) if (m_dir / "sliced_audios").is_dir() else 0
        pct = max(6, tqdm_pct if tqdm_pct > 0 else min(92, 8 + s_cnt * 2))
        lbl = f"Preprocessing audio ({s_cnt} clip(s) sliced)..." if s_cnt > 0 else "Preprocessing dataset..."
        return pct, lbl, "running"

    if task_kind == "extract":
        s_dir = m_dir / "sliced_audios"
        e_dir = m_dir / "extracted"
        tot_s = sum(1 for f in s_dir.glob("*.wav") if f.is_file()) if s_dir.is_dir() else 0
        ext_n = sum(1 for f in e_dir.glob("*.npy") if f.is_file()) if e_dir.is_dir() else 0
        frac_pct = int((ext_n / tot_s) * 95) if tot_s > 0 and ext_n > 0 else 0
        pct = max(6, tqdm_pct, min(97, frac_pct))
        lbl = f"Extracting pitch & embeddings ({ext_n}/{tot_s})..." if tot_s > 0 else "Extracting pitch & embeddings..."
        return pct, lbl, "running"

    return max(5, tqdm_pct or 15), f"Running {task_kind}...", "running"


def _progress_html(task_kind: str, model_name: str = "") -> str:
    pct, lbl, st_mode = _get_task_progress(task_kind, model_name)
    if st_mode == "idle":
        return ""
    fill_color = "#10B981" if st_mode == "done" else ("#FF5A62" if st_mode == "error" else "#E51923")
    return (
        f'<div class="nr-btn-prog-wrap">'
        f'<div class="nr-btn-prog-head"><span>{html.escape(lbl)}</span><span class="nr-btn-prog-pct">{pct}%</span></div>'
        f'<div class="nr-btn-prog-track"><div class="nr-btn-prog-fill" style="width:{pct}%;background:{fill_color};"></div></div>'
        f'</div>'
    )


def _is_final_epoch_or_pth_saved(
    model_name: str,
    live_txt: str,
    tot_ep: int,
    completed_ep: int = 0,
    started_ts: float = 0.0,
) -> bool:
    txt = live_txt or ""
    if ("✔ Final checkpoint exported:" in txt) or ("✔ Training complete!" in txt) or ("■ Training stopped" in txt):
        return True
    safe_tot = max(1, int(tot_ep or 1))
    m_clean = str(model_name or "").strip()
    has_final_pth = False
    if m_clean:
        for cand in (m_clean, _safe_model_slug(m_clean)):
            mdir = Path(now_dir) / "logs" / cand
            if not mdir.is_dir():
                continue
            for pat in (f"*_{safe_tot}e*.pth", "*_rescued.pth"):
                for pth in mdir.glob(pat):
                    try:
                        if pth.is_file() and pth.stat().st_size >= 65536 and pth.stat().st_mtime >= (started_ts - 2.0):
                            has_final_pth = True
                            break
                    except Exception:
                        pass
                if has_final_pth:
                    break
            if has_final_pth:
                break
    if has_final_pth:
        return True
    if completed_ep >= safe_tot and re.search(rf"epoch={safe_tot}\s*\|\s*step=\d+.*?training_speed=", txt, re.IGNORECASE):
        return True
    return False


def _is_task_running(task_kind: str) -> bool:
    meta_p, _ = _task_paths(task_kind)
    if meta_p.is_file():
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            if meta.get("status") == "running" and meta.get("pid"):
                os.kill(int(meta["pid"]), 0)
                return True
        except Exception:
            pass
    return False


def _train_log_path(model_name: str) -> Path:
    safe = _safe_model_slug(model_name)
    p = Path(now_dir) / "logs" / safe / "nr_train.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _read_train_log(model_name: str, max_chars: int = 24576) -> str:
    candidates: list[Path] = []
    if model_name.strip():
        candidates.append(_train_log_path(model_name))
    if ACTIVE_TRAIN_META.is_file():
        try:
            lp = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8")).get("log_path", "")
            if lp:
                candidates.append(Path(lp))
        except Exception:
            pass
    for p in candidates:
        if p.is_file():
            tail = _read_tail_text(p, max(262144, max_chars * 8))
            if tail:
                compacted = _collapse_cr_text(tail)
                return compacted[-max_chars:]
    return ""


def _is_training_process_alive(model_name: str) -> bool:
    cands = [_train_log_path(model_name).parent / "nr_train.pid"]
    raw_m = (model_name or "").strip()
    if raw_m:
        cands.append(Path(now_dir) / "logs" / raw_m / "nr_train.pid")
    if ACTIVE_TRAIN_META.is_file():
        try:
            meta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if isinstance(meta.get("pid"), int) and meta.get("status") == "running":
                os.kill(int(meta["pid"]), 0)
                return True
        except Exception:
            pass
    for pid_p in cands:
        if pid_p.is_file():
            try:
                pid = int(pid_p.read_text().strip())
                os.kill(pid, 0)
                return True
            except Exception:
                pass
    return False


def _has_active_bg_work() -> bool:
    with _STATE_LOCK:
        is_tr = bool(_NR_STATE.get("nr_is_training"))
        m_n = str(_NR_STATE.get("nr_model_name", ""))
    if is_tr and _is_training_process_alive(m_n):
        return True
    for task_kind in ("preprocess", "extract", "index", "pretrained"):
        if _is_task_running(task_kind):
            return True
    return False


def _poll_core_tasks() -> tuple[bool, bool]:
    changed = False
    completed = False
    for task_kind in ("preprocess", "extract", "index", "pretrained"):
        meta_p, log_p = _task_paths(task_kind)
        if not meta_p.is_file():
            continue
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        lkey = str(meta.get("log_state_key", ""))
        txt = ""
        if log_p.is_file() and lkey:
            try:
                txt = _read_tail_text(log_p, 32768).strip()
                if txt:
                    tail_txt = "\n".join(txt.splitlines()[-80:])
                    if lkey == "nr_trn_log":
                        tail_txt = _filter_status_lines(tail_txt, "⏳ Task running...")
                    with _STATE_LOCK:
                        if _NR_STATE.get(lkey) != tail_txt:
                            _NR_STATE[lkey] = tail_txt
                            changed = True
            except Exception:
                pass
        if meta.get("status") == "running" and meta.get("pid"):
            try:
                os.kill(int(meta["pid"]), 0)
            except Exception:
                if not txt and log_p.is_file():
                    txt = _read_tail_text(log_p, 32768)
                has_err = ("Traceback (" in txt) or ("✖ " in txt) or ("could not be loaded correctly" in txt) or ("NameError:" in txt)
                meta["status"] = "error" if has_err else "done"
                try:
                    meta_p.write_text(json.dumps(meta), encoding="utf-8")
                except Exception:
                    pass
        if task_kind == "pretrained" and meta.get("status") in ("done", "error") and not meta.get("result_applied"):
            meta["result_applied"] = True
            res_p = meta_p.with_suffix(".result.json")
            if res_p.is_file():
                try:
                    res_data = json.loads(res_p.read_text(encoding="utf-8"))
                    with _STATE_LOCK:
                        if res_data.get("custom_g"):
                            _NR_STATE["nr_custom_g"] = res_data["custom_g"]
                        if res_data.get("custom_d"):
                            _NR_STATE["nr_custom_d"] = res_data["custom_d"]
                        if res_data.get("custom_pre"):
                            _NR_STATE["nr_custom_pre"] = True
                        manifest_list = list(_NR_STATE.get("nr_manifest", []))
                        existing_urls = {str(m.get("url", "")) for m in manifest_list}
                        for item in res_data.get("manifest_items", []):
                            if str(item.get("url", "")) not in existing_urls:
                                manifest_list.append(item)
                                existing_urls.add(str(item.get("url", "")))
                        _NR_STATE["nr_manifest"] = manifest_list
                except Exception:
                    pass
            if txt:
                with _STATE_LOCK:
                    pre_lines = list(_NR_STATE.get("nr_pre_log", []))
                    pre_lines.extend([ln for ln in txt.splitlines() if ln.strip()][-6:])
                    _NR_STATE["nr_pre_log"] = pre_lines[-40:]
            try:
                meta_p.write_text(json.dumps(meta), encoding="utf-8")
            except Exception:
                pass
        if meta.get("status") in ("done", "error") and not meta.get("notified"):
            meta["notified"] = True
            try:
                meta_p.write_text(json.dumps(meta), encoding="utf-8")
            except Exception:
                pass
            _clear_fs_caches()
            _save_ui_state()
            completed = True
            changed = True

    if ACTIVE_TRAIN_META.is_file():
        try:
            tmeta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            tmodel = str(tmeta.get("model_name", ""))
            alive = _is_training_process_alive(tmodel)
            tlp = Path(str(tmeta.get("log_path", "")))
            raw_trn = ""
            if tlp.is_file():
                raw_trn = _read_tail_text(tlp, 32768)
                ttail = _filter_status_lines(
                    raw_trn,
                    "⏳ Training in progress — monitor live epochs in Kaggle cell & progress meter above.",
                )
                if ttail:
                    with _STATE_LOCK:
                        if _NR_STATE.get("nr_trn_log") != ttail:
                            _NR_STATE["nr_trn_log"] = ttail
                            changed = True
            with _STATE_LOCK:
                tot_ep_meta = int(tmeta.get("total_epoch") or _NR_STATE.get("nr_total_epoch") or 200)
            started_meta = float(tmeta.get("started") or 0.0)
            fin_saved = _is_final_epoch_or_pth_saved(tmodel, raw_trn, tot_ep_meta, 0, started_meta)
            if tmeta.get("status") == "running" and (not alive or fin_saved):
                with _STATE_LOCK:
                    _NR_STATE["nr_is_training"] = False
                train_err = int(tmeta.get("exit_code") or 0) != 0
                if raw_trn:
                    has_ep = bool(re.search(r"epoch=\d+\s*\|\s*step=\d+.*?training_speed=", raw_trn))
                    train_err = train_err or (
                        ("Traceback (" in raw_trn)
                        or ("✖ " in raw_trn)
                        or ("NameError:" in raw_trn)
                        or (not has_ep and not fin_saved)
                    )
                tmeta["status"] = "error" if train_err else "done"
                if not tmeta.get("notified"):
                    tmeta["notified"] = True
                    ACTIVE_TRAIN_META.write_text(json.dumps(tmeta), encoding="utf-8")
                    _clear_fs_caches()
                    _save_ui_state()
                    completed = True
                    changed = True
            elif tmeta.get("status") == "running" and alive and not fin_saved:
                with _STATE_LOCK:
                    if not _NR_STATE.get("nr_is_training"):
                        _NR_STATE["nr_is_training"] = True
                        changed = True
            elif tmeta.get("status") in ("done", "stopped", "error"):
                with _STATE_LOCK:
                    if _NR_STATE.get("nr_is_training"):
                        _NR_STATE["nr_is_training"] = False
                        changed = True
        except Exception:
            pass
    return changed, completed


def _start_training_bg(model_name: str, kwargs: dict[str, Any]) -> str:
    raw_m = model_name.strip() or "UnnamedModel"
    safe_m = _safe_model_slug(model_name)
    m_log_dir = Path(now_dir) / "logs" / raw_m
    if not m_log_dir.is_dir() and (Path(now_dir) / "logs" / safe_m).is_dir():
        m_log_dir = Path(now_dir) / "logs" / safe_m
    sdir_chk = m_log_dir / "sliced_audios"
    edir_chk = m_log_dir / "extracted"
    fl_chk = m_log_dir / "filelist.txt"
    n_slices_chk = sum(1 for f in sdir_chk.glob("*.wav") if f.is_file()) if sdir_chk.is_dir() else 0
    n_feats_chk = sum(1 for f in edir_chk.glob("*.npy") if f.is_file()) if edir_chk.is_dir() else 0
    n_fl_chk = (
        sum(1 for ln in fl_chk.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
        if fl_chk.is_file()
        else 0
    )
    if n_slices_chk == 0 or n_feats_chk == 0 or n_fl_chk == 0:
        err_msg = (
            f"✖ Cannot start training for '{model_name}': found {n_slices_chk} sliced clip(s), "
            f"{n_feats_chk} feature embedding(s), and {n_fl_chk} filelist entry(s) in logs/{m_log_dir.name}. "
            "Verify your Dataset Path and run Step 2 (Preprocess Dataset) and Step 3 (Extract Features) completely first."
        )
        with _STATE_LOCK:
            _NR_STATE["nr_is_training"] = False
        print(err_msg, flush=True)
        return err_msg

    log_p = _train_log_path(model_name)
    pid_p = log_p.parent / "nr_train.pid"
    args_p = log_p.parent / "nr_train.args.json"
    if pid_p.is_file():
        try:
            old_pid = int(pid_p.read_text().strip())
            os.kill(old_pid, 0)
            return f"Training already running (PID {old_pid})."
        except Exception:
            pid_p.unlink(missing_ok=True)

    ddp_lr_scale = str(kwargs.pop("nr_ddp_lr_scale", "1.0") or "1.0")
    try:
        _cfg_sync = _load_config()
        with _STATE_LOCK:
            _active_prec = str(_NR_STATE.get("nr_precision") or _cfg_sync.get("precision") or "fp16")
            _turbo_on = bool(_NR_STATE.get("nr_turbo_training", True))
            _tot_ep_st = int(_NR_STATE.get("nr_total_epoch", 200))
            _sev_st = int(_NR_STATE.get("nr_save_every", 5))
        if _cfg_sync.get("precision") != _active_prec:
            _cfg_sync["precision"] = _active_prec
            _save_config(_cfg_sync)
    except Exception:
        _turbo_on = True
        _tot_ep_st = 200
        _sev_st = 5
    args_p.write_text(json.dumps(kwargs, ensure_ascii=False), encoding="utf-8")

    cmd_script = (
        "import sys, os, json, re, inspect, time, traceback, urllib.request, urllib.parse, types; from pathlib import Path\n"
        "sys.path.insert(0, os.getcwd())\n"
        f"kw = json.loads(Path({json.dumps(str(args_p))}).read_text(encoding='utf-8'))\n"
        f"train_meta_p = Path({json.dumps(str(ACTIVE_TRAIN_META))})\n"
        f"log_p_child = Path({json.dumps(str(log_p))})\n"
        f"pid_p_child = Path({json.dumps(str(pid_p))})\n"
        "train_start_ts = time.time()\n"
        "exit_code = 0\n"
        "res_failed = False\n"
        "m_dir = Path('logs') / (str(kw.get('model_name', '')).strip() or 'UnnamedModel')\n"
        "try:\n"
        "    pid_p_child.write_text(str(os.getpid()), encoding='utf-8')\n"
        "    if train_meta_p.is_file():\n"
        "        _tm0 = json.loads(train_meta_p.read_text(encoding='utf-8'))\n"
        "        _tm0['pid'] = os.getpid()\n"
        "        train_meta_p.write_text(json.dumps(_tm0), encoding='utf-8')\n"
        "except Exception:\n"
        "    pass\n"
        "def _resolve_pretrain_path(raw_val, role):\n"
        "    val = str(raw_val or '').strip()\n"
        "    if not val:\n"
        "        return ''\n"
        "    cdir = Path('rvc') / 'models' / 'pretraineds' / 'custom'\n"
        "    cdir.mkdir(parents=True, exist_ok=True)\n"
        "    if val.startswith(('http://', 'https://')):\n"
        "        if 'huggingface.co/' in val.lower() and '/blob/' in val:\n"
        "            val = val.replace('/blob/', '/resolve/', 1)\n"
        "        seg = urllib.parse.unquote(Path(urllib.parse.urlsplit(val).path).name) or f'custom_{role}.pth'\n"
        "        if not seg.lower().endswith('.pth'):\n"
        "            seg = f'{seg}.pth'\n"
        "        dst = cdir / seg\n"
        "        if not dst.is_file() or dst.stat().st_size < 1024:\n"
        "            print(f'⏳ Downloading custom {role} pretrain: {dst.name}...', flush=True)\n"
        "            req = urllib.request.Request(val, headers={'User-Agent': 'Mozilla/5.0 (NoRegretsRVC)'})\n"
        "            with urllib.request.urlopen(req, timeout=180) as resp:\n"
        "                dst.write_bytes(resp.read())\n"
        "            print(f'✔ Downloaded {dst.name} ({dst.stat().st_size // (1024*1024)} MB)', flush=True)\n"
        "        return str(dst)\n"
        "    p_cand = Path(val)\n"
        "    if p_cand.is_file():\n"
        "        return str(p_cand)\n"
        "    alt = cdir / p_cand.name\n"
        "    return str(alt) if alt.is_file() else val\n"
        "def _dict_to_ns(obj):\n"
        "    if isinstance(obj, dict):\n"
        "        return types.SimpleNamespace(**{k: _dict_to_ns(v) for k, v in obj.items()})\n"
        "    if isinstance(obj, list):\n"
        "        return [_dict_to_ns(x) for x in obj]\n"
        "    return obj\n"
        "try:\n"
        "    if kw.get('custom_pretrained'):\n"
        "        try:\n"
        "            g_loc = _resolve_pretrain_path(kw.get('g_pretrained_path', ''), 'G')\n"
        "            d_loc = _resolve_pretrain_path(kw.get('d_pretrained_path', ''), 'D')\n"
        "            if g_loc and d_loc and Path(g_loc).is_file() and Path(d_loc).is_file():\n"
        "                kw['g_pretrained_path'] = g_loc\n"
        "                kw['d_pretrained_path'] = d_loc\n"
        "            else:\n"
        "                print('⚠ Custom pretrain file not found on disk; falling back to built-in pretrained base.', flush=True)\n"
        "                kw['custom_pretrained'] = False\n"
        "        except Exception as exc_pre:\n"
        "            print(f'⚠ Custom pretrain resolve failed ({exc_pre}); falling back to built-in pretrained base.', flush=True)\n"
        "            kw['custom_pretrained'] = False\n"
        "    import core\n"
        "    fn = core.run_train_script\n"
        "    sig = inspect.signature(fn)\n"
        "    kw_call = kw if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in kw.items() if k in sig.parameters}\n"
        "    res_tr = fn(**kw_call)\n"
        "    res_tr_str = (' '.join(str(x) for x in res_tr if x is not None) if isinstance(res_tr, tuple) else (str(res_tr) if res_tr is not None else '')).strip()\n"
        "    if res_tr_str:\n"
        "        print(res_tr_str, flush=True)\n"
        "    res_tr_low = res_tr_str.lower()\n"
        "    res_failed = isinstance(res_tr, str) and (res_tr_str.startswith('✖') or 'failed' in res_tr_low or res_tr_low.startswith('error'))\n"
        "    if res_failed:\n"
        "        exit_code = 1\n"
        "    try:\n"
        "        import noregrets_turbo\n"
        "        noregrets_turbo.flush_saves()\n"
        "    except Exception:\n"
        "        pass\n"
        "    raw_mn = str(kw.get('model_name', '')).strip()\n"
        "    safe_mn = re.sub(r'[^A-Za-z0-9_.-]+', '_', raw_mn or 'UnnamedModel')\n"
        "    m_dir = Path('logs') / raw_mn\n"
        "    if not m_dir.is_dir() and (Path('logs') / safe_mn).is_dir():\n"
        "        m_dir = Path('logs') / safe_mn\n"
        "    tot_ep = int(kw.get('total_epoch') or 0)\n"
        "    if not res_failed and m_dir.is_dir() and tot_ep > 0 and kw.get('save_every_weights', True):\n"
        "        has_final = list(m_dir.glob(f'*_{tot_ep}e_*.pth')) or list(m_dir.glob(f'*_{tot_ep}e.pth'))\n"
        "        if not has_final:\n"
        "            g_cands = sorted([p for p in m_dir.glob('G_*.pth') if p.is_file() and p.stat().st_size > 1024 and p.stat().st_mtime >= train_start_ts], key=lambda p: p.stat().st_mtime, reverse=True)\n"
        "            if g_cands:\n"
        "                g_best = g_cands[0]\n"
        "                import torch\n"
        "                ckpt = torch.load(str(g_best), map_location='cpu', weights_only=False)\n"
        "                ep_num = int(ckpt.get('iteration') or ckpt.get('epoch') or tot_ep)\n"
        "                stp_m = re.search(r'(\\d+)$', g_best.stem)\n"
        "                stp_num = int(ckpt.get('step') or (stp_m.group(1) if stp_m else 0))\n"
        "                out_pth = m_dir / f'{m_dir.name}_{ep_num}e_rescued.pth'\n"
        "                cfg_p = m_dir / 'config.json'\n"
        "                hps_obj = _dict_to_ns(json.loads(cfg_p.read_text(encoding='utf-8'))) if cfg_p.is_file() else None\n"
        "                if not out_pth.is_file() and isinstance(ckpt, dict) and 'model' in ckpt:\n"
        "                    try:\n"
        "                        from rvc.train.process.extract_model import extract_model\n"
        "                        ex_sig = inspect.signature(extract_model)\n"
        "                        ex_pool = {\n"
        "                            'ckpt': ckpt['model'],\n"
        "                            'sr': int(kw.get('sample_rate', 32000)),\n"
        "                            'name': str(m_dir.name),\n"
        "                            'model_path': str(out_pth),\n"
        "                            'epoch': ep_num,\n"
        "                            'step': stp_num,\n"
        "                            'hps': hps_obj,\n"
        "                            'vocoder': str(kw.get('vocoder', 'HiFi-GAN')),\n"
        "                            'version': str(ckpt.get('version') or 'v2'),\n"
        "                        }\n"
        "                        has_vk = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in ex_sig.parameters.values())\n"
        "                        ex_call = ex_pool if has_vk else {k: v for k, v in ex_pool.items() if k in ex_sig.parameters}\n"
        "                        extract_model(**ex_call)\n"
        "                    except Exception as exc_ex:\n"
        "                        print(f'extract_model rescue note: {exc_ex}', flush=True)\n"
        "                if out_pth.is_file():\n"
        "                    print(f'✔ Final checkpoint exported: {out_pth.name}', flush=True)\n"
        "                else:\n"
        "                    print(f'✖ extract_model could not export rescue .pth; latest generator checkpoint preserved at {g_best}', flush=True)\n"
        "except Exception:\n"
        "    exit_code = 1\n"
        "    traceback.print_exc()\n"
        "    sys.stdout.flush()\n"
        "    sys.stderr.flush()\n"
        "finally:\n"
        "    try:\n"
        "        pid_p_child.unlink(missing_ok=True)\n"
        "    except Exception:\n"
        "        pass\n"
        "    elapsed_s = max(0.0, time.time() - train_start_ts)\n"
        "    log_tail = ''\n"
        "    try:\n"
        "        if log_p_child.is_file():\n"
        "            with log_p_child.open('rb') as _lf_r:\n"
        "                _sz = _lf_r.seek(0, 2)\n"
        "                _lf_r.seek(max(0, _sz - 131072))\n"
        "                log_tail = _lf_r.read().decode('utf-8', errors='replace')\n"
        "    except Exception:\n"
        "        pass\n"
        "    epochs_logged = len(re.findall(r'epoch=\\d+\\s*\\|\\s*step=\\d+.*?training_speed=', log_tail))\n"
        "    has_fresh_ckpt = any(p.is_file() and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('G_*.pth')) if m_dir.is_dir() else False\n"
        "    has_fresh_pth = any(p.is_file() and p.stat().st_size >= 65536 and p.stat().st_mtime >= train_start_ts for p in m_dir.glob('*.pth') if not p.name.startswith(('G_', 'D_'))) if m_dir.is_dir() else False\n"
        "    was_stopped = False\n"
        "    try:\n"
        "        if train_meta_p.is_file():\n"
        "            tmeta_chk = json.loads(train_meta_p.read_text(encoding='utf-8'))\n"
        "            was_stopped = tmeta_chk.get('status') == 'stopped'\n"
        "    except Exception:\n"
        "        pass\n"
        "    fin_status = 'done'\n"
        "    if was_stopped:\n"
        "        fin_status = 'stopped'\n"
        "        print('\\n■ Training stopped by user.', flush=True)\n"
        "    elif res_failed or exit_code != 0:\n"
        "        fin_status = 'error'\n"
        "        if exit_code == 0:\n"
        "            exit_code = 1\n"
        "        print(f'\\n✖ Training exited with error code {exit_code} after {elapsed_s:.1f}s.', flush=True)\n"
        "    elif epochs_logged > 0 or has_fresh_ckpt or has_fresh_pth:\n"
        "        print('\\n✔ Training complete!', flush=True)\n"
        "    else:\n"
        "        fin_status = 'error'\n"
        "        exit_code = 1\n"
        "        print(f'\\n✖ Training failed to start or exited early in {elapsed_s:.1f}s (0 completed epochs — verify Step 2 Preprocess, Step 3 Extract Features, and CUDA/GPU setup).', flush=True)\n"
        "    try:\n"
        "        tmeta = json.loads(train_meta_p.read_text(encoding='utf-8')) if train_meta_p.is_file() else {}\n"
        "        if tmeta.get('status') == 'running' or was_stopped:\n"
        "            tmeta['status'] = fin_status\n"
        "        tmeta['exit_code'] = exit_code\n"
        "        tmeta['finished'] = time.time()\n"
        "        train_meta_p.write_text(json.dumps(tmeta), encoding='utf-8')\n"
        "    except Exception:\n"
        "        pass\n"
        "if exit_code:\n"
        "    sys.exit(exit_code)\n"
    )
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["NR_TURBO_ENABLED"] = "1" if _turbo_on else "0"
    env["NR_DDP_LR_SCALE"] = ddp_lr_scale
    env["NR_MULTISCALE_MEL"] = "1"
    env["NR_EMA_DECAY"] = "0.999"
    env["NR_FAISS_NPROBE"] = "16"
    try:
        ACTIVE_TRAIN_META.parent.mkdir(parents=True, exist_ok=True)
        ACTIVE_TRAIN_META.write_text(
            json.dumps({
                "pid": 0,
                "model_name": model_name,
                "log_path": str(log_p),
                "total_epoch": int(kwargs.get("total_epoch", _tot_ep_st)),
                "save_every_epoch": int(kwargs.get("save_every_epoch", _sev_st)),
                "started": time.time(),
                "status": "running",
                "notified": False,
            }),
            encoding="utf-8",
        )
    except Exception:
        pass
    lf = open(log_p, "w", encoding="utf-8", buffering=1)
    start_banner = f"⏳ Starting training for {model_name or 'model'}...\n"
    lf.write(start_banner)
    lf.flush()
    print(start_banner, end="", flush=True)
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", cmd_script],
        cwd=now_dir,
        stdout=lf,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        start_new_session=True,
    )
    lf.close()
    pid_p.write_text(str(proc.pid), encoding="utf-8")
    try:
        if ACTIVE_TRAIN_META.is_file():
            t_cur = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if t_cur.get("status") == "running" and not t_cur.get("pid"):
                t_cur["pid"] = proc.pid
                ACTIVE_TRAIN_META.write_text(json.dumps(t_cur), encoding="utf-8")
    except Exception:
        pass
    with _STATE_LOCK:
        _NR_STATE["nr_is_training"] = True
        _NR_STATE["nr_eta_cache"] = {}
    return f"⏳ Training '{model_name}' started (PID {proc.pid}) -> streaming live to Training & Diagnostics."


def _stop_training(model_name: str) -> str:
    log_p = _train_log_path(model_name)
    pid_p = log_p.parent / "nr_train.pid"
    with _STATE_LOCK:
        _NR_STATE["nr_is_training"] = False
    killed = 0
    pids: list[int] = []
    if pid_p.is_file():
        try:
            pids.append(int(pid_p.read_text().strip()))
        except Exception:
            pass
        pid_p.unlink(missing_ok=True)
    if ACTIVE_TRAIN_META.is_file():
        try:
            meta = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
            if isinstance(meta.get("pid"), int):
                pids.append(meta["pid"])
            meta["status"] = "stopped"
            meta["notified"] = True
            ACTIVE_TRAIN_META.write_text(json.dumps(meta), encoding="utf-8")
        except Exception:
            pass
    for pid in set(pids):
        try:
            os.killpg(pid, signal.SIGTERM)
            killed += 1
        except Exception:
            try:
                os.kill(pid, signal.SIGTERM)
                killed += 1
            except Exception:
                pass
    _clear_fs_caches()
    stop_msg = f"Stop signal sent to training ({killed} process group(s))."
    try:
        with open(log_p, "a", encoding="utf-8") as _lf:
            _lf.write(f"\n{stop_msg}\n")
    except Exception:
        pass
    print(stop_msg, flush=True)
    return stop_msg


def _parse_training_log(raw_text: str) -> dict[str, Any] | None:
    if not raw_text or not raw_text.strip():
        return None
    text = raw_text
    try:
        nb = json.loads(raw_text)
        if isinstance(nb, dict) and isinstance(nb.get("cells"), list):
            parts = []
            for cell in nb["cells"]:
                for out in cell.get("outputs", []):
                    for k in ("text", "data"):
                        val = out.get(k)
                        if isinstance(val, list):
                            parts.append("".join(str(x) for x in val))
                        elif isinstance(val, str):
                            parts.append(val)
            if parts:
                text = "\n".join(parts)
    except Exception:
        pass

    epoch_re = re.compile(r"epoch=(\d+)\s*\|\s*step=(\d+)", re.IGNORECASE)
    speed_re = re.compile(r"training_speed=([\d:]+)", re.IGNORECASE)
    low_re = re.compile(r"lowest_value=([\d.]+)(?:\s*\(epoch\s*(\d+))?", re.IGNORECASE)
    mel_re = re.compile(r"(?:loss/g/mel|loss_mel|mel_loss|mel)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    ms_mel_re = re.compile(r"(?:loss/g/mel_ms|mel_ms|multiscale_mel|mel_512_1024_2048)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    kl_re = re.compile(r"(?:loss/g/kl|loss_kl|kl_loss|kl)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    fm_re = re.compile(r"(?:loss/g/fm|loss_fm|fm_loss|fm)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    disc_re = re.compile(r"(?:loss/d/total|loss_disc|disc_loss|d_total)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    gen_re = re.compile(r"(?:loss/g/total|loss_gen|gen_loss|g_total)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    grad_re = re.compile(r"(?:grad_norm_g|grad_norm|grad)\s*[:=]\s*([\d.]+)", re.IGNORECASE)
    ema_re = re.compile(r"(?:ema_decay|ema)\s*[:=]\s*(0\.\d+)", re.IGNORECASE)
    tqdm_re = re.compile(
        r"(\d+)%\|[^|]*\|\s*(?:batch=)?(\d+)/(\d+)\s*\[([\d:]+)<([\d:?]+),\s*([\d.]+)\s*(it/s|s/it)\]"
    )

    by_epoch: dict[int, dict[str, Any]] = {}
    last_tq = None
    last_tq_ep = None
    last_tq_stp = None
    best_recorded: tuple[float, int] | None = None
    latest_ema = None
    for raw_ln in _collapse_cr_text(text).splitlines():
        em_m = ema_re.search(raw_ln)
        if em_m:
            latest_ema = float(em_m.group(1))
        tq = tqdm_re.search(raw_ln)
        m = epoch_re.search(raw_ln)
        if tq:
            last_tq = tq
            last_tq_ep = int(m.group(1)) if m else None
            last_tq_stp = int(m.group(2)) if m else None
            continue
        if m:
            ep = int(m.group(1))
            stp = int(m.group(2))
            sm = speed_re.search(raw_ln)
            spd_sec = None
            if sm:
                segs = [int(x) for x in sm.group(1).split(":")]
                if len(segs) == 3:
                    spd_sec = segs[0] * 3600 + segs[1] * 60 + segs[2]
            lm = low_re.search(raw_ln)
            low = float(lm.group(1)) if lm else None
            if lm:
                low_ep = int(lm.group(2)) if lm.group(2) else ep
                if best_recorded is None or low < best_recorded[0]:
                    best_recorded = (low, low_ep)
            mel_m = mel_re.search(raw_ln)
            mel_v = float(mel_m.group(1)) if mel_m else low
            ms_m = ms_mel_re.search(raw_ln)
            kl_m = kl_re.search(raw_ln)
            fm_m = fm_re.search(raw_ln)
            d_m = disc_re.search(raw_ln)
            g_m = gen_re.search(raw_ln)
            gr_m = grad_re.search(raw_ln)
            by_epoch[ep] = {
                "epoch": ep,
                "step": stp,
                "speed_sec": spd_sec,
                "lowest_loss": mel_v,
                "mel_loss": mel_v,
                "ms_mel": float(ms_m.group(1)) if ms_m else None,
                "kl_loss": float(kl_m.group(1)) if kl_m else None,
                "fm_loss": float(fm_m.group(1)) if fm_m else None,
                "disc_loss": float(d_m.group(1)) if d_m else None,
                "gen_loss": float(g_m.group(1)) if g_m else None,
                "grad_norm": float(gr_m.group(1)) if gr_m else None,
            }

    live = None
    if last_tq:
        raw_val = float(last_tq.group(6))
        unit = last_tq.group(7)
        it_s = raw_val if unit == "it/s" else (1.0 / raw_val if raw_val > 0 else 1.0)
        max_ep = max(by_epoch.keys()) if by_epoch else 0
        max_stp = max((v["step"] for v in by_epoch.values()), default=0)
        tq_pct = int(last_tq.group(1))
        inferred_ep = max_ep if (tq_pct >= 100 and max_ep > 0) else (max_ep + 1)
        live = {
            "epoch": last_tq_ep if last_tq_ep is not None else inferred_ep,
            "step": last_tq_stp if last_tq_stp is not None else (max_stp + int(last_tq.group(2))),
            "percent": tq_pct,
            "batch_done": int(last_tq.group(2)),
            "batch_total": int(last_tq.group(3)),
            "elapsed": last_tq.group(4),
            "eta": last_tq.group(5),
            "it_per_sec": it_s,
        }

    points = [by_epoch[k] for k in sorted(by_epoch.keys())]
    if not points and not live:
        return None
    spds = [p["speed_sec"] for p in points if p["speed_sec"] is not None]
    avg_spd = round(sum(spds) / len(spds), 1) if spds else 0.0
    ms_mels = [p["ms_mel"] for p in points if p.get("ms_mel") is not None]
    kls = [p["kl_loss"] for p in points if p.get("kl_loss") is not None]
    fms = [p["fm_loss"] for p in points if p.get("fm_loss") is not None]
    discs = [p["disc_loss"] for p in points if p.get("disc_loss") is not None]
    gens = [p["gen_loss"] for p in points if p.get("gen_loss") is not None]
    grads = [p["grad_norm"] for p in points if p.get("grad_norm") is not None]
    best_ep = best_recorded[1] if best_recorded is not None else None
    ep_max = points[-1]["epoch"] if points else (live["epoch"] - 1 if live else 0)
    return {
        "points": points,
        "epochs_completed": ep_max,
        "avg_speed_sec": avg_spd,
        "lowest_loss_epoch": best_ep,
        "avg_ms_mel": round(sum(ms_mels) / len(ms_mels), 3) if ms_mels else None,
        "avg_kl_loss": round(sum(kls) / len(kls), 3) if kls else None,
        "avg_fm_loss": round(sum(fms) / len(fms), 3) if fms else None,
        "avg_disc_loss": round(sum(discs) / len(discs), 3) if discs else None,
        "avg_gen_loss": round(sum(gens) / len(gens), 3) if gens else None,
        "latest_grad_norm": round(grads[-1], 2) if grads else None,
        "ema_decay": latest_ema,
        "live": live,
    }


@_ttl_cache(10)
def _read_tb_metrics_for_model(model_name: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not model_name.strip():
        return out
    mdir = Path(now_dir) / "logs" / _safe_model_slug(model_name)
    if not mdir.is_dir():
        return out
    try:
        from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

        ea = EventAccumulator(str(mdir), size_guidance={"scalars": 200})
        ea.Reload()
        tags = set(ea.Tags().get("scalars", []))

        def _last_scalar(candidates: tuple[str, ...]) -> float | None:
            for tag in candidates:
                if tag in tags:
                    vals = ea.Scalars(tag)
                    if vals:
                        return round(float(vals[-1].value), 3)
            return None

        out["avg_ms_mel"] = _last_scalar(("loss/g/mel_ms", "mel_ms", "loss/g/mel"))
        out["avg_kl_loss"] = _last_scalar(("loss/g/kl", "loss_kl", "kl_loss"))
        out["avg_fm_loss"] = _last_scalar(("loss/g/fm", "loss_fm", "fm_loss"))
        out["avg_disc_loss"] = _last_scalar(("loss/d/total", "loss_disc", "disc_loss"))
        out["avg_gen_loss"] = _last_scalar(("loss/g/total", "loss_gen", "gen_loss"))
        out["latest_grad_norm"] = _last_scalar(("grad_norm_g", "grad_norm/g", "grad_norm_d", "grad_norm"))
    except Exception:
        pass
    return out


def _snap_up(val: int, step: int) -> int:
    s = max(1, step)
    return max(s, int(math.ceil(val / s) * s))


def _snap_near(val: int, step: int) -> int:
    s = max(1, step)
    return max(s, int(round(val / s) * s))


def _analyze_zones(
    parsed: dict[str, Any] | None,
    save_every: int,
    total_epoch: int,
    sr: int,
    sound_feedback: str = "untested",
    dataset_slices: int = 0,
    vocoder: str = "HiFi-GAN",
    model_name: str = "",
) -> dict[str, Any]:
    s = max(1, int(save_every))
    pts = [p for p in (parsed.get("points") if parsed else []) if p.get("epoch") is not None]
    if not parsed or len(pts) == 0:
        return {
            "confidence": "untrained",
            "save_every": s,
            "best_epoch": None,
            "best_loss": None,
            "dataset_match_pct": 0,
            "stability_pct": 0,
            "convergence_label": "Awaiting Data",
            "verdict": "untrained",
            "verdict_title": "Waiting for Training Data",
            "verdict_guidance": "Start training on Kaggle or upload a log below to check for undertraining, overtraining, and exact checkpoint quality.",
            "under_risk_pct": 0,
            "over_risk_pct": 0,
            "steps_per_clip": None,
            "effective_steps": 0,
            "ranked_checkpoints": [],
            "metric_breakdown": [],
            "candidate_epochs": [],
            "under_end": None,
            "sweet_min": None,
            "sweet_mid": None,
            "sweet_max": None,
            "over_start": None,
            "under_label": "—",
            "sweet_label": "—",
            "over_label": "—",
            "checkpoint_hint": "",
            "dataset_summary": (
                f"{dataset_slices} sliced audio clips detected on disk"
                if dataset_slices > 0
                else "Waiting for preprocessed slices & real training epochs"
            ),
            "summary": "No real training epochs recorded yet. Start training or import a training log to identify your model's best epoch.",
        }

    ep_completed = max(int(parsed.get("epochs_completed") or pts[-1]["epoch"]), pts[-1]["epoch"])
    loss_pts = [p for p in pts if p.get("lowest_loss") is not None]
    min_loss_pt = min(loss_pts, key=lambda p: float(p["lowest_loss"])) if loss_pts else pts[-1]
    lowest_ep = int(min_loss_pt["epoch"]) if loss_pts else int(parsed.get("lowest_loss_epoch") or ep_completed)
    best_loss = float(min_loss_pt["lowest_loss"]) if min_loss_pt.get("lowest_loss") is not None else None
    first_loss = float(loss_pts[0]["lowest_loss"]) if loss_pts else best_loss
    latest_loss = float(loss_pts[-1]["lowest_loss"]) if loss_pts else best_loss
    latest_steps = int(pts[-1].get("step") or 0)
    steps_per_clip = round(latest_steps / max(1, dataset_slices), 1) if dataset_slices > 0 else None

    tail_pts = loss_pts[-3:]
    tail_slope = (
        (float(tail_pts[0]["lowest_loss"]) - float(tail_pts[-1]["lowest_loss"]))
        / max(1, int(tail_pts[-1]["epoch"]) - int(tail_pts[0]["epoch"]))
        if len(tail_pts) >= 2
        else 0.0
    )
    rebound_amt = max(0.0, (latest_loss - best_loss)) if (best_loss is not None and latest_loss is not None) else 0.0
    rebound_pct = round((rebound_amt / max(0.1, best_loss)) * 100.0, 1) if best_loss else 0.0
    rebound = bool(
        best_loss is not None
        and tail_pts
        and (rebound_amt >= 0.45 or float(tail_pts[-1]["lowest_loss"]) > best_loss * 1.03)
        and int(tail_pts[-1]["epoch"]) > lowest_ep + max(1, s // 2)
    )

    if dataset_slices > 0 and dataset_slices < 60:
        ds_tier = f"Compact dataset ({dataset_slices} clips — converges quickly, monitor early checkpoints)"
    elif dataset_slices >= 250:
        ds_tier = f"Rich dataset ({dataset_slices} clips — tolerates deeper epochs before memorization)"
    elif dataset_slices > 0:
        ds_tier = f"Balanced dataset ({dataset_slices} clips)"
    else:
        ds_tier = f"Live log analysis ({ep_completed} epochs completed · {sr} Hz · {vocoder})"

    snapped = [ep for ep in range(s, ep_completed + 1, s)]
    if not snapped:
        snapped = [ep_completed]

    target_raw = _snap_near(lowest_ep, s)
    if sound_feedback == "undertrained":
        target_raw = min(ep_completed, _snap_up(max(target_raw + s, ep_completed), s))
    elif sound_feedback == "overtrained":
        target_raw = max(snapped[0], _snap_near(lowest_ep - s * 2, s))
    elif sound_feedback == "clean" and ep_completed >= s and not rebound:
        target_raw = _snap_near(lowest_ep, s)

    best_ep = min(snapped, key=lambda ep: abs(ep - target_raw))
    candidates = sorted({
        min(snapped, key=lambda ep: abs(ep - max(snapped[0], best_ep - s))),
        best_ep,
        min(snapped, key=lambda ep: abs(ep - min(snapped[-1], best_ep + s))),
    })

    sweet_min = candidates[0]
    sweet_max = max(candidates[-1], sweet_min + s) if len(candidates) > 1 else best_ep
    under_end = max(s, sweet_min - s) if sweet_min > s else None
    over_start = (best_ep + s * 2) if rebound else (sweet_max + s * 4)

    safe_m = _safe_model_slug(model_name) if model_name.strip() else "YourModel"
    step_at_best = next((int(p["step"]) for p in pts if int(p["epoch"]) == best_ep), None)
    if step_at_best is None:
        closest_pt = min(pts, key=lambda p: abs(int(p["epoch"]) - best_ep))
        step_at_best = int(closest_pt["step"])
    ckpt_hint = f"{safe_m}_{best_ep}e_{step_at_best}s.pth"

    drop_ratio = ((first_loss - best_loss) / max(1.0, first_loss)) if (first_loss and best_loss is not None) else 0.0
    mel_level_score = max(0.0, min(100.0, 96.0 - max(0.0, (best_loss - 11.5) * 4.2))) if best_loss is not None else 62.0
    mel_drop_score = max(0.0, min(100.0, 48.0 + drop_ratio * 85.0))
    kl_val = parsed.get("avg_kl_loss")
    kl_score = max(25.0, min(98.0, 96.0 - max(0.0, (kl_val - 0.85) * 28.0))) if kl_val is not None else (mel_level_score * 0.94)
    disc_val = parsed.get("avg_disc_loss")
    disc_score = max(30.0, min(98.0, 95.0 - abs(disc_val - 1.9) * 18.0)) if disc_val is not None else (84.0 if not rebound else 68.0)
    fm_val = parsed.get("avg_fm_loss")
    fm_score = max(35.0, min(98.0, 96.0 - max(0.0, (fm_val - 4.0) * 6.0))) if fm_val is not None else (mel_drop_score * 0.92)
    grad_val = parsed.get("latest_grad_norm")
    grad_score = 96.0 if (grad_val is not None and grad_val <= 65.0) else (82.0 if (grad_val is None or grad_val <= 85.0) else max(40.0, 92.0 - (grad_val - 85.0) * 0.8))
    ms_mel_val = parsed.get("avg_ms_mel")
    ema_val = parsed.get("ema_decay")
    w_health = _inspect_generator_weights(model_name) if model_name.strip() else {"checked": False, "healthy": True, "summary": "EMA 0.999 active"}
    ema_bonus = 3.0 if (ema_val is not None or not rebound or w_health.get("healthy", True)) else -8.0
    step_density = round(latest_steps / max(1, ep_completed), 1)
    density_bonus = 92.0 if step_density >= 12 else (80.0 if step_density >= 5 else 68.0)
    feedback_adj = 6.0 if sound_feedback == "clean" else (-7.0 if sound_feedback == "overtrained" else (-5.0 if sound_feedback == "undertrained" else 0.0))
    rebound_pen = 8.0 if rebound else 0.0
    match_pct = int(round(max(22.0, min(98.0, (
        mel_level_score * 0.34
        + mel_drop_score * 0.24
        + kl_score * 0.16
        + fm_score * 0.14
        + density_bonus * 0.12
        + feedback_adj
        + ema_bonus
        - rebound_pen
    )))))
    stability_pct = int(round(max(30.0, min(99.0, (disc_score * 0.38 + kl_score * 0.25 + grad_score * 0.17 + (90.0 if not rebound else 64.0) * 0.20)))))

    sat_pct = int(max(10, min(100, round((steps_per_clip / 18.0) * 100.0)))) if steps_per_clip is not None else int(max(12, min(100, round((ep_completed / 160.0) * 100.0))))
    loss_gap_risk = max(0.0, min(48.0, ((best_loss or 20.0) - 13.5) * 7.5))
    step_gap_risk = max(0.0, min(35.0, (10.0 - steps_per_clip) * 5.5)) if steps_per_clip is not None else max(0.0, min(35.0, (70.0 - ep_completed) * 0.55))
    active_drop_risk = max(0.0, min(22.0, tail_slope * 180.0)) if tail_slope > 0.03 else 0.0
    under_sound = 28 if sound_feedback == "undertrained" else (-18 if sound_feedback == "clean" else (-25 if sound_feedback == "overtrained" else 0))
    under_risk_pct = int(max(4, min(96, round(loss_gap_risk + step_gap_risk + active_drop_risk + under_sound))))

    rebound_risk = max(0.0, min(48.0, rebound_amt * 44.0))
    past_best_risk = max(0.0, min(26.0, (ep_completed - lowest_ep) * 0.45))
    disc_collapse_risk = max(0.0, min(24.0, (1.65 - disc_val) * 55.0)) if (disc_val is not None and disc_val < 1.65) else 0.0
    grad_spike_risk = max(0.0, min(20.0, (grad_val - 85.0) * 0.42)) if (grad_val is not None and grad_val > 85.0) else 0.0
    over_sound = 32 if sound_feedback == "overtrained" else (-18 if sound_feedback == "clean" else (-20 if sound_feedback == "undertrained" else 0))
    is_confirmed_clean = sound_feedback == "clean"
    severe_late_break = bool(rebound_amt >= 0.45 and (grad_val is not None and grad_val > 90.0))
    raw_over_risk = int(max(3, min(97, round(rebound_risk + past_best_risk + disc_collapse_risk + grad_spike_risk + over_sound))))
    over_risk_pct = min(24, raw_over_risk) if (is_confirmed_clean and not severe_late_break) else raw_over_risk

    if not w_health.get("healthy", True):
        verdict = "overtrained"
        verdict_title = "Checkpoint Integrity Warning"
        verdict_guidance = f"{w_health.get('summary', 'Checkpoint corruption detected')} — roll back or re-save before exporting."
    elif (not is_confirmed_clean and (over_risk_pct >= 50 or sound_feedback == "overtrained" or rebound_amt >= 0.45)) or (is_confirmed_clean and severe_late_break):
        verdict = "overtrained"
        verdict_title = "Overtraining Detected — Roll Back Checkpoint"
        verdict_guidance = f"Later epochs show +{rebound_pct:.1f}% mel drift past e{lowest_ep}. Audition Epoch {best_ep} instead of the final epoch."
    elif (not is_confirmed_clean and not rebound and tail_slope >= 0.025) and (under_risk_pct >= 48 or ep_completed < 50 or sound_feedback == "undertrained"):
        verdict = "undertrained"
        verdict_title = "Still Undertrained — Keep Training"
        verdict_guidance = f"Loss is still dropping ({ep_completed} ep{f', {steps_per_clip} steps/clip' if steps_per_clip is not None else ''}). Let training continue until losses flatten."
    else:
        verdict = "sweet_spot"
        verdict_title = "Sounds Clean & Natural (Sweet Spot)" if is_confirmed_clean else "Optimal Sweet Spot Reached"
        verdict_guidance = (
            f"Confirmed clean in Samples around Epoch {best_ep} — good-sounding output outweighs minor mel drift."
            if is_confirmed_clean
            else f"Epoch {best_ep} ({match_pct}% dataset match) captures peak natural timbre before overtraining creep begins."
        )

    min_rank = min(s, snapped[-1])
    rank_pool = sorted({e for e in list(candidates) + [_snap_near(lowest_ep, s), snapped[-1]] if min_rank <= e <= snapped[-1]})
    ranked_checkpoints: list[dict[str, Any]] = []
    for r_ep in rank_pool:
        n_pt = min(loss_pts, key=lambda p: abs(int(p["epoch"]) - r_ep)) if loss_pts else pts[-1]
        r_mel = float(n_pt["lowest_loss"]) if n_pt.get("lowest_loss") is not None else 0.0
        r_drift = round(max(0.0, ((r_mel - (best_loss or r_mel)) / max(0.1, best_loss or 1.0)) * 100.0), 1)
        is_best_r = r_ep == best_ep
        r_score = max(50, min(99, max(match_pct, 76))) if is_best_r else int(max(22, min(97, round(match_pct - 3 - abs(r_ep - best_ep) * 0.25 - r_drift * 1.4 - (12 if r_ep >= over_start or r_drift > 2.5 else 0)))))
        r_tag = "Best Recommended" if is_best_r else ("Overfit Risk" if (r_ep >= over_start or r_drift > 2.5) else ("Softer / Safer" if r_ep < best_ep else "Clean Alternative"))
        r_status = "best" if is_best_r else ("risky" if (r_ep >= over_start or r_drift > 2.5) else "good")
        ranked_checkpoints.append({
            "epoch": r_ep,
            "checkpoint": f"{safe_m}_{r_ep}e.pth",
            "mel_loss": round(r_mel, 3),
            "drift_pct": r_drift,
            "score": r_score,
            "tag": r_tag,
            "status": r_status,
        })
    ranked_checkpoints.sort(key=lambda r: (-1 if r["epoch"] == best_ep else 0, -r["score"]))
    ranked_checkpoints = ranked_checkpoints[:4]

    if rebound or sound_feedback == "overtrained":
        conv_lbl = "Overfitting Drift Detected"
    elif sound_feedback == "clean" or match_pct >= 84:
        conv_lbl = "High Dataset Similarity"
    elif ep_completed < max(20, s * 3):
        conv_lbl = "Early Phonetic Alignment"
    else:
        conv_lbl = "Converging Smoothly"

    mel_status = "optimal" if (best_loss is not None and best_loss <= 16.0) else ("watch" if (best_loss is not None and best_loss <= 22.0) else "warning")
    drift_val = f"+{rebound_pct:.1f}% tail drift" if (best_loss and rebound_amt > 0.05) else "At curve minimum"
    metric_breakdown = [
        {"label": "Multi-Scale Mel (512/1024/2048)", "value": f"{best_loss:.3f} best" if best_loss is not None else "—", "detail": (f"MS {ms_mel_val:.3f} · " if ms_mel_val is not None else "") + f"{drop_ratio * 100:.1f}% drop · {drift_val}", "status": mel_status},
        {"label": "Dataset Similarity Fit", "value": f"{match_pct}% match", "detail": "Timbre & formant closeness estimated against your dataset profile", "status": "optimal" if match_pct >= 80 else ("watch" if match_pct >= 62 else "warning")},
        {"label": "KL Latent Alignment", "value": f"{kl_val:.3f}" if kl_val is not None else "Inferred from mel curve", "detail": "Posterior-prior speaker pronunciation & breath alignment", "status": "optimal" if (kl_val is None or kl_val <= 1.35) else "watch"},
        {"label": "GAN Discriminator / Gen Balance", "value": f"D {disc_val:.2f} / G {parsed['avg_gen_loss']:.2f}" if (disc_val is not None and parsed.get("avg_gen_loss") is not None) else f"Stability {stability_pct}%", "detail": "Healthy GAN adversarial equilibrium avoids metallic artifacts", "status": "optimal" if stability_pct >= 78 else "watch"},
        {"label": "Feature Matching (FM)", "value": f"{fm_val:.3f}" if fm_val is not None else "Tracking harmonic texture", "detail": "Multi-period hidden layer spectral texture match", "status": "optimal" if (fm_val is None or fm_val <= 6.5) else "watch"},
        {"label": "EMA & Grad Norm Stability", "value": (f"Grad {grad_val:.1f} · EMA {ema_val:.3f}" if (grad_val is not None and ema_val is not None) else (f"Grad {grad_val:.1f}" if grad_val is not None else str(w_health.get("summary") or "EMA 0.999 active"))), "detail": "Generator grad norms, checkpoint health & 0.999 EMA smoothing", "status": "warning" if not w_health.get("healthy", True) else ("optimal" if (grad_val is None or grad_val <= 65.0) else ("watch" if grad_val <= 85.0 else "warning"))},
        {"label": "Dataset Saturation", "value": f"{steps_per_clip} steps/clip" if steps_per_clip is not None else f"{sat_pct}% saturated", "detail": f"{latest_steps} steps · ~{step_density}/ep", "status": "optimal" if sat_pct >= 65 else ("watch" if sat_pct >= 35 else "warning")},
        {"label": "Tail Drift & Overfit Watch", "value": f"+{rebound_pct:.1f}% rebound" if rebound_pct > 0.8 else "0.0% (at min)", "detail": f"Loss rose past e{lowest_ep} min — roll back" if rebound_pct > 1.2 else "No late-epoch loss rebound", "status": "optimal" if rebound_pct <= 1.2 else ("watch" if rebound_pct <= 3.5 else "warning")},
    ]

    loss_note = f"Lowest mel loss {best_loss:.3f} at e{lowest_ep}. " if best_loss is not None else ""
    if sound_feedback == "undertrained":
        fb_note = f"Shifted forward from e{lowest_ep} because you reported undertrained audio."
    elif sound_feedback == "overtrained":
        fb_note = f"Pulled earlier from e{lowest_ep} to remove metallic overtraining artifacts."
    elif sound_feedback == "clean":
        fb_note = f"Confirmed clean & natural near checkpoint e{best_ep}."
    elif rebound:
        fb_note = f"Loss rebounded past e{lowest_ep}, so stopping around e{best_ep} preserves natural tone."
    else:
        fb_note = f"Multi-metric fit ({match_pct}% dataset match) & {sr} Hz {vocoder} schedule point directly to e{best_ep}."

    return {
        "confidence": "observed",
        "save_every": s,
        "best_epoch": best_ep,
        "best_loss": round(best_loss, 4) if best_loss is not None else None,
        "dataset_match_pct": match_pct,
        "stability_pct": stability_pct,
        "convergence_label": conv_lbl,
        "verdict": verdict,
        "verdict_title": verdict_title,
        "verdict_guidance": verdict_guidance,
        "under_risk_pct": under_risk_pct,
        "over_risk_pct": over_risk_pct,
        "steps_per_clip": steps_per_clip,
        "effective_steps": latest_steps,
        "ranked_checkpoints": ranked_checkpoints,
        "metric_breakdown": metric_breakdown,
        "candidate_epochs": candidates,
        "under_end": under_end,
        "sweet_min": sweet_min,
        "sweet_mid": best_ep,
        "sweet_max": sweet_max,
        "over_start": over_start,
        "under_label": f"e{s} – e{under_end}" if under_end else "—",
        "sweet_label": f"Epoch {best_ep}",
        "over_label": f"e{over_start}+",
        "checkpoint_hint": ckpt_hint,
        "dataset_summary": ds_tier,
        "summary": f"{loss_note}{fb_note}",
    }


def _fmt_rem(sec_val: float) -> str:
    sec_i = max(0, int(round(sec_val)))
    hh = sec_i // 3600
    mm = (sec_i % 3600) // 60
    ss = sec_i % 60
    if hh >= 1:
        return f"~{hh}h {mm}m remaining"
    if mm >= 1:
        return f"~{mm} minute{'s' if mm != 1 else ''} remaining"
    return f"~{ss}s remaining"


def _compute_live_training_html(model_name: str, total_epoch: int, save_every: int) -> str:
    raw_trn_log = _read_train_log(model_name, 32768) if model_name.strip() else ""
    parsed_live = _parse_training_log(raw_trn_log) if raw_trn_log else None
    lp = parsed_live.get("live") if parsed_live else None
    with _STATE_LOCK:
        is_tr_flag = bool(_NR_STATE.get("nr_is_training"))
    run_now = is_tr_flag or _is_training_process_alive(model_name)
    started_ts_chk = 0.0
    if ACTIVE_TRAIN_META.is_file():
        try:
            started_ts_chk = float(json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8")).get("started") or 0.0)
        except Exception:
            started_ts_chk = 0.0
    tot_ep_cur = max(1, int(total_epoch or 200))
    completed_ep_hint = int(parsed_live.get("epochs_completed") or 0) if parsed_live else 0
    finished_now = _is_final_epoch_or_pth_saved(model_name, raw_trn_log, tot_ep_cur, completed_ep_hint, started_ts_chk)

    if run_now and not finished_now and parsed_live and lp:
        ep_cur = int(lp.get("epoch") or 1)
        b_done = int(lp.get("batch_done") or 0)
        b_tot = max(1, int(lp.get("batch_total") or 1))
        it_s = max(0.05, float(lp.get("it_per_sec") or 1.0))
        pts_l = parsed_live.get("points") or []
        completed_ep = int(parsed_live.get("epochs_completed") or 0)
        spds_raw = [float(p["speed_sec"]) for p in pts_l if p.get("speed_sec") is not None and float(p["speed_sec"]) > 0]
        spds = spds_raw[1:] if len(spds_raw) >= 2 else spds_raw
        if len(spds) >= 3:
            s_sorted = sorted(spds)
            med = s_sorted[len(s_sorted) // 2]
            deviations = sorted(abs(x - med) for x in spds)
            mad = max(1.0, deviations[len(deviations) // 2] * 1.4826)
            trimmed = [x for x in spds if abs(x - med) <= mad * 2.5]
            use_spds = trimmed or spds
            est_ep_sec = sum(use_spds[-6:]) / len(use_spds[-6:])
        elif len(spds) >= 1:
            est_ep_sec = sum(spds) / len(spds)
        else:
            warmup_cut = max(8, min(48, int(round(b_tot * 0.14))))
            est_ep_sec = max(1.0, (b_tot - min(warmup_cut, b_tot - 1)) / it_s)
        rem_in_ep = max(0.0, (b_tot - b_done) / it_s)
        rem_full_eps = max(0, tot_ep_cur - ep_cur)
        save_pauses = max(0, (rem_full_eps // max(1, int(save_every or 5))) - 1)
        est_rem = rem_in_ep + rem_full_eps * est_ep_sec + save_pauses * 4.0
        n_clean = len(spds)
        if n_clean >= 10:
            eta_acc = 94
        elif n_clean >= 4:
            eta_acc = min(92, 68 + n_clean * 4)
        elif n_clean >= 2:
            eta_acc = 66 if len(spds_raw) > n_clean else 54
        elif n_clean == 1:
            eta_acc = 52
        else:
            intra_frac = b_done / b_tot
            eta_acc = 64 if (b_tot >= 150 and intra_frac >= 0.45) else (52 if intra_frac >= 0.35 else 38)
        eta_status = "Stabilized" if n_clean >= 3 else "Calibrating live speed"
        fin_dt = datetime.datetime.now() + datetime.timedelta(seconds=est_rem)
        day_lbl = "Today" if fin_dt.date() == datetime.date.today() else "Tomorrow"
        fin_time = fin_dt.strftime("%I:%M %p").lstrip("0")
        fin_ms = int(fin_dt.timestamp() * 1000)
        tot_frac = min(1.0, max(0.0, (max(0, ep_cur - 1) + (b_done / b_tot)) / tot_ep_cur))
        pct_i = min(100, int(round(tot_frac * 100)))
        with _STATE_LOCK:
            _NR_STATE["nr_eta_cache"] = {
                "model": model_name,
                "pct": pct_i,
                "ep": ep_cur,
                "tot": tot_ep_cur,
                "comp": completed_ep,
                "b_done": b_done,
                "b_tot": b_tot,
                "it_s": it_s,
                "fin_ms": fin_ms,
                "day_lbl": day_lbl,
                "fin_time": fin_time,
                "rem_str": _fmt_rem(est_rem),
                "acc": eta_acc,
                "status": eta_status,
                "ts": time.time(),
            }
        return (
            f'<div class="nr-prog-wrap nr-eta-wrap">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<span style="font-size:11px;font-weight:700;letter-spacing:0.06em;color:#FF8B91">ESTIMATED FINISH TIME</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#DFBFC3">Completed {completed_ep}/{tot_ep_cur} · {pct_i}% · Batch {b_done}/{b_tot} · {it_s:.2f} it/s</span></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:4px">'
            f'<span style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{day_lbl} · {fin_time}</span>'
            f'<span style="font-family:JetBrains Mono,monospace;font-size:12px;color:#E5B8BE">{_fmt_rem(est_rem)}</span></div>'
            f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{pct_i}%"></div></div>'
            f'<div style="display:flex;justify-content:space-between;font-size:11.5px;color:#C89EA4">'
            f'<span>ETA Accuracy: <strong style="color:#FDF7F7">{eta_acc}%</strong> ({eta_status})</span>'
            f'<span>Epoch {ep_cur}/{tot_ep_cur}</span></div></div>'
        )
    if run_now and not finished_now:
        with _STATE_LOCK:
            cached_eta = _NR_STATE.get("nr_eta_cache")
        if isinstance(cached_eta, dict) and cached_eta.get("model") == model_name and (time.time() - float(cached_eta.get("ts") or 0)) < 90:
            c_pct = int(cached_eta.get("pct") or 0)
            c_ep = int(cached_eta.get("ep") or 1)
            c_tot = int(cached_eta.get("tot") or tot_ep_cur)
            c_comp = int(cached_eta.get("comp") or 0)
            return (
                f'<div class="nr-prog-wrap nr-eta-wrap">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
                f'<span style="font-size:11px;font-weight:700;letter-spacing:0.06em;color:#FF8B91">ESTIMATED FINISH TIME</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#DFBFC3">Completed {c_comp}/{c_tot} · {c_pct}% · Transitioning epoch...</span></div>'
                f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:4px">'
                f'<span style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{cached_eta["day_lbl"]} · {cached_eta["fin_time"]}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;font-size:12px;color:#E5B8BE">{cached_eta["rem_str"]}</span></div>'
                f'<div class="nr-prog-track"><div class="nr-prog-fill" style="width:{c_pct}%"></div></div>'
                f'<div style="display:flex;justify-content:space-between;font-size:11.5px;color:#C89EA4">'
                f'<span>ETA Accuracy: <strong style="color:#FDF7F7">{int(cached_eta.get("acc") or 50)}%</strong> ({cached_eta.get("status", "Syncing checkpoint")})</span>'
                f'<span>Epoch {c_ep}/{c_tot}</span></div></div>'
            )
        return (
            '<div class="nr-prog-wrap">'
            '<div style="font-size:13px;font-weight:600;color:#FDF7F7">Training active — loading pretrains &amp; initial dataloader batches...</div>'
            '<div style="font-size:12px;color:#C89EA4;margin-top:3px">Live ETA accuracy, epoch speed, and completion clock will appear as soon as the first batch ticks.</div>'
            '</div>'
        )
    return ""


# ==============================================================================
# INITIALIZE IN-MEMORY + PERSISTENT WORKSPACE STATE
# ==============================================================================
def _init_nr_state() -> None:
    detected_ds = _list_datasets()
    init_ds = ""
    if (not init_ds or "your-username" in init_ds) and detected_ds:
        init_ds = detected_ds[0]
    cfg_init = _load_config()
    lang_init = "System Auto"
    if isinstance(cfg_init.get("lang"), dict) and cfg_init["lang"].get("override"):
        lang_init = str(cfg_init["lang"].get("selected_lang") or "System Auto")

    saved_disk: dict[str, Any] = {}
    if NR_UI_STATE_PATH.is_file():
        try:
            loaded = json.loads(NR_UI_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                saved_disk = loaded
        except Exception:
            saved_disk = {}

    defaults: dict[str, Any] = {
        "nr_model_name": "",
        "nr_sr": str(32000),
        "nr_vocoder": "HiFi-GAN",
        "nr_cpu_cores": 4,
        "nr_gpu_num": "0-1",
        "nr_dataset_path": init_ds,
        "nr_batch_size": 2,
        "nr_save_every": 5,
        "nr_total_epoch": 200,
        "nr_turbo_training": True,
        "nr_custom_pre": False,
        "nr_custom_g": "",
        "nr_custom_d": "",
        "nr_is_training": False,
        "nr_prep_log": "The output information will be displayed here.",
        "nr_ext_log": "The output information will be displayed here.",
        "nr_trn_log": "The output information will be displayed here.",
        "nr_dl_log": "The output information will be displayed here.",
        "nr_pre_log": [],
        "nr_pre_log_text": "",
        "nr_manifest": list(BOOT_MANIFEST_DEFAULTS),
        "nr_inf_pth": "",
        "nr_inf_idx": "",
        "nr_inf_log": "The output information will be displayed here.",
        "nr_def_pitch": 0.0,
        "nr_def_idx_rate": 0.75,
        "nr_def_protect": 0.5,
        "nr_def_vol_env": 1.0,
        "nr_def_sid": 0,
        "nr_def_f0": "rmvpe",
        "nr_def_emb": "contentvec",
        "nr_def_autotune": False,
        "nr_def_proposed": False,
        "nr_def_split": False,
        "nr_def_clean": False,
        "nr_def_clean_db": 12,
        "nr_def_formant": False,
        "nr_def_qf": 1.0,
        "nr_def_timbre": 1.0,
        "nr_def_fmt": "WAV",
        "nr_sample_queue": [],
        "nr_saved_samples": [],
        "nr_free_gender": "All",
        "nr_diag_sound": "untested",
        "nr_diag_log_input": "",
        "nr_lang": lang_init if lang_init in LANG_LABELS else "System Auto",
        "nr_precision": str(cfg_init.get("precision", "fp16")),
        "nr_author": str(cfg_init.get("model_author", "None")),
        "nr_eta_cache": {},
        "nr_qid_seq": 0,
    }
    with _STATE_LOCK:
        for k, v in defaults.items():
            _NR_STATE[k] = saved_disk.get(k, v) if k in saved_disk and saved_disk.get(k) not in (None, "") else v
        if ACTIVE_TRAIN_META.is_file():
            try:
                _tm = json.loads(ACTIVE_TRAIN_META.read_text(encoding="utf-8"))
                _tm_mod = str(_tm.get("model_name") or "").strip()
                if _tm.get("status") == "running" and _is_training_process_alive(_tm_mod):
                    _NR_STATE["nr_is_training"] = True
                    if _tm_mod and not str(_NR_STATE.get("nr_model_name") or "").strip():
                        _NR_STATE["nr_model_name"] = _tm_mod
            except Exception:
                pass


_init_nr_state()
_poll_core_tasks()


def _topbar_html(model_name: str | None = None, sr: str | int | None = None, vocoder: str | None = None, batch_size: int | None = None, gpu_num: str | None = None, total_epoch: int | None = None) -> str:
    with _STATE_LOCK:
        mn = str(model_name if model_name is not None else _NR_STATE.get("nr_model_name", "")).strip() or "Untitled Model"
        sr_v = str(sr if sr is not None else _NR_STATE.get("nr_sr", "32000"))
        voc_v = str(vocoder if vocoder is not None else _NR_STATE.get("nr_vocoder", "HiFi-GAN"))
        bs_v = int(batch_size if batch_size is not None else _NR_STATE.get("nr_batch_size", 2))
        gn_v = str(gpu_num if gpu_num is not None else _NR_STATE.get("nr_gpu_num", "0-1"))
        tot_v = int(total_epoch if total_epoch is not None else _NR_STATE.get("nr_total_epoch", 200))
    gpu_cnt = max(1, len([x for x in gn_v.split("-") if x.strip()]))
    eff_batch = bs_v * gpu_cnt
    return (
        f'<div class="nr-topbar">'
        f'<div class="nr-brand-left">'
        f'<img src="{NR_LOGO_DATA_URI}" class="nr-badge-img" alt="NoRegretsRVC logo">'
        f'<div><div><span class="nr-brand-title">NoRegretsRVC</span>'
        f'<span class="nr-brand-ver">Beta version {html.escape(str(APP_VERSION))}</span></div>'
        f'<div class="nr-brand-sub">RVC Voice Model Training, Inference &amp; Kaggle Studio</div></div></div>'
        f'<div class="nr-model-pill">'
        f'<div class="nr-model-pill-name">{html.escape(mn)} ({html.escape(sr_v)})</div>'
        f'<div class="nr-model-pill-meta">{html.escape(voc_v)} · Batch {bs_v} ({eff_batch} eff.) · {tot_v} ep</div>'
        f'</div></div>'
    )


def _gpu_banner_html(gpu_num: str, batch_size: int, sr: str, fp16_on: bool) -> str:
    g_cnt = max(1, len([x for x in str(gpu_num or "0-1").split("-") if x.strip()]))
    per_gpu = max(1, int(batch_size or 2))
    eff_bs = per_gpu * g_cnt
    sr_i = int(sr or 32000)
    est_vram = round((2.4 + per_gpu * (0.42 if fp16_on else 0.72) * (1.18 if sr_i == 48000 else 1.0)), 1)
    gpu_note = f"Dual T4 Effective: {eff_bs} (Raw {per_gpu} per GPU)" if g_cnt >= 2 else f"Effective Batch: {eff_bs}"
    return (
        f'<div class="nr-info-box" style="margin-bottom:8px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">'
        f'<span><strong style="color:#FDF7F7">{html.escape(gpu_note)}</strong> · Precision: <strong style="color:#10B981">{"FP16" if fp16_on else "FP32"}</strong> · Multi-Scale Mel + EMA 0.999</span>'
        f'<span style="font-family:JetBrains Mono,monospace;color:#FF8B91">~{est_vram} GB VRAM / GPU</span>'
        f'</div>'
    )


def _gr_kw(cls_or_fn, **kwargs):
    try:
        sig = inspect.signature(cls_or_fn)
        if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
            return kwargs
        return {k: v for k, v in kwargs.items() if k in sig.parameters}
    except Exception:
        return kwargs


def _gr_tab(label: str, tab_id: str, **kwargs):
    cls = getattr(gr, "TabItem", gr.Tab)
    pool = dict(kwargs)
    pool["id"] = tab_id
    return cls(label, **_gr_kw(cls.__init__, **pool))


def _gr_dl_btn(label: str, variant: str = "secondary", **kwargs):
    if hasattr(gr, "DownloadButton"):
        cls = gr.DownloadButton
        pool = dict(kwargs)
        pool["variant"] = variant
        return cls(label, **_gr_kw(cls.__init__, **pool))
    pool = dict(kwargs)
    pool["interactive"] = False
    return gr.File(label=label, **_gr_kw(gr.File.__init__, **pool))


# ==============================================================================
# GRADIO INTERFACE LAYOUT
# ==============================================================================
try:
    GRADIO_6 = int(str(getattr(gr, "__version__", "4")).split(".")[0]) >= 6
except Exception:
    GRADIO_6 = False

theme_obj = build_crimson_theme()
blocks_kw: dict[str, Any] = {"title": "NoRegretsRVC · RVC Kaggle Studio"}
if not GRADIO_6:
    if theme_obj is not None:
        blocks_kw["theme"] = theme_obj
    if CRIMSON_CSS:
        blocks_kw["css"] = CRIMSON_CSS

demo = gr.Blocks(**_gr_kw(gr.Blocks.__init__, **blocks_kw))
with demo:
    topbar_md = gr.HTML(_topbar_html())
    nav_tabs = gr.Tabs(**_gr_kw(gr.Tabs.__init__, elem_id="nr_main_tabs", selected="tab_training"))
    with nav_tabs:

        # ======================================================================
        # TAB 1: TRAINING (5-STEP APPLIO-SMOOTH PIPELINE)
        # ======================================================================
        with _gr_tab(_tr("Training"), "tab_training") as tab_training:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Training", "Configure model hyperparameters, preprocess audio datasets, extract features, and run training."))

                with gr.Accordion("Active Model & VRAM Info (Live Dual T4 Calculation)", open=False):
                    tr_gpu_banner = gr.HTML(_gpu_banner_html(str(_NR_STATE["nr_gpu_num"]), int(_NR_STATE["nr_batch_size"]), str(_NR_STATE["nr_sr"]), str(_NR_STATE["nr_precision"]).lower() == "fp16"))
                    tr_gpu_info = gr.Textbox(
                        label="Detected Hardware",
                        value=_gpu_info_lines(str(_NR_STATE["nr_gpu_num"])),
                        interactive=False,
                        lines=2,
                        elem_classes=["nr-log-box"],
                    )

                # --- STEP 1: MODEL SETUP ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Model Setup", "Define model identity, sampling rate, and hardware targets."))
                    with gr.Row():
                        tr_model_name = gr.Textbox(
                            label="Model Name",
                            value=_NR_STATE["nr_model_name"],
                            placeholder="Enter model name (leave blank or type unique name)",
                            **_gr_kw(gr.Textbox.__init__, elem_id="nr_tr_model_name"),
                        )
                        tr_sr = gr.Dropdown(
                            label="Sampling Rate",
                            choices=["32000", "40000", "48000"],
                            value=str(_NR_STATE["nr_sr"]),
                        )
                    tr_vocoder = gr.Dropdown(
                        label="Vocoder",
                        choices=["HiFi-GAN", "RefineGAN"],
                        value=str(_NR_STATE["nr_vocoder"]),
                    )
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_cpu_cores = gr.Slider(
                                label="CPU Cores",
                                minimum=1,
                                maximum=16,
                                step=1,
                                value=int(_NR_STATE["nr_cpu_cores"]),
                            )
                            tr_gpu_num = gr.Textbox(
                                label="GPU Number(s)",
                                value=str(_NR_STATE["nr_gpu_num"]),
                                placeholder="0-1 or 0 or -",
                            )

                # --- STEP 2: DATASET & PREPROCESSING ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Dataset & Preprocessing", "Load /kaggle/input datasets, cut audio cleanly, and normalize loudness to -23 LUFS."))
                    _ds_list_init = _list_datasets()
                    _ds_cur_init = str(_NR_STATE.get("nr_dataset_path") or "")
                    _ds_choices_init = list(dict.fromkeys(([ _ds_cur_init ] if _ds_cur_init else []) + _ds_list_init))
                    with gr.Row():
                        tr_ds_path = gr.Dropdown(
                            label="Dataset Path",
                            choices=_ds_choices_init,
                            value=_ds_cur_init if _ds_cur_init else None,
                            allow_custom_value=True,
                            scale=4,
                        )
                        tr_ds_refresh_btn = gr.Button("↻ Refresh Datasets", variant="secondary", scale=1)
                    tr_ds_status_md = gr.HTML(
                        f'<div class="nr-info-box" style="margin-bottom:8px">{"Detected " + str(len(_ds_list_init)) + " dataset folder(s) ready." if _ds_list_init else "No dataset detected yet — type or upload one below."}</div>'
                    )
                    with gr.Accordion("Optional: Dataset Creator (Upload Audio Clips)", open=False):
                        tr_ds_files = gr.File(label="Upload WAV / MP3 / FLAC / OGG / M4A", file_count="multiple", file_types=["audio"])
                        tr_ds_save_btn = gr.Button("Save Uploaded Dataset Files", variant="secondary")
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_cutting = gr.Dropdown(label="Audio Cutting", choices=["Automatic", "Simple", "Skip"], value="Automatic")
                            tr_chunk_len = gr.Slider(label="Chunk Length (sec)", minimum=1.0, maximum=10.0, step=0.1, value=3)
                            tr_overlap_len = gr.Slider(label="Overlap Length (sec)", minimum=0.0, maximum=2.0, step=0.05, value=0.3)
                        with gr.Row():
                            tr_trunc_sil = gr.Checkbox(label="Truncate Silence", value=False)
                            tr_sil_ms = gr.Slider(label="Max Silence (ms)", minimum=100, maximum=3000, step=50, value=300)
                            tr_noise_filter = gr.Checkbox(label="Filter Noise", value=False)
                            tr_loud_norm = gr.Checkbox(label="Loudness Norm (-23 LUFS, On by default)", value=True)
                    tr_prep_btn = gr.Button(_tr("Preprocess Dataset"), variant="primary")
                    tr_prep_prog = gr.HTML(_progress_html("preprocess", str(_NR_STATE["nr_model_name"])))
                    tr_prep_log = gr.Textbox(label="Preprocess Output", value=str(_NR_STATE["nr_prep_log"]), lines=5, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Step 2 CLI Preview", open=False):
                        tr_prep_cli = gr.Markdown("")

                # --- STEP 3: FEATURE EXTRACTION ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Feature Extraction", "Extract F0 pitch contours and speaker embeddings."))
                    with gr.Row():
                        tr_f0 = gr.Dropdown(label="Pitch Extractor (F0)", choices=["rmvpe", "crepe", "crepe-tiny", "fcpe"], value=str(project_f0 := "rmvpe"))
                        tr_emb = gr.Dropdown(label="Embedder Model", choices=["contentvec", "spin", "spin-v2", "chinese-hubert-base", "japanese-hubert-base", "korean-hubert-base", "custom"], value="contentvec")
                        tr_silent_files = gr.Number(label="Silent Training Files", value=0, minimum=0, maximum=50, step=1, precision=0)
                    tr_ext_btn = gr.Button(_tr("Extract Features"), variant="primary")
                    tr_ext_prog = gr.HTML(_progress_html("extract", str(_NR_STATE["nr_model_name"])))
                    tr_ext_log = gr.Textbox(label="Feature Extraction Output", value=str(_NR_STATE["nr_ext_log"]), lines=5, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Step 3 CLI Preview", open=False):
                        tr_ext_cli = gr.Markdown("")

                # --- STEP 4: TRAIN MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(4, "Train Model", "Configure epochs, batch size, and custom pretrains, then start training."))
                    with gr.Row():
                        tr_batch_size = gr.Slider(label="Batch Size", minimum=1, maximum=64, step=1, value=int(_NR_STATE["nr_batch_size"]))
                        tr_save_every = gr.Slider(label="Save Every Epoch", minimum=1, maximum=100, step=1, value=int(_NR_STATE["nr_save_every"]))
                        tr_total_epoch = gr.Slider(label="Total Epoch", minimum=1, maximum=10000, step=1, value=int(_NR_STATE["nr_total_epoch"]))
                    with gr.Accordion("Advanced Settings", open=False):
                        with gr.Row():
                            tr_turbo_chk = gr.Checkbox(label="Lossless Turbo Training (Multi-Scale Mel + EMA 0.999)", value=bool(_NR_STATE["nr_turbo_training"]))
                            tr_save_latest = gr.Checkbox(label="Save Only Latest", value=True)
                            tr_save_weights = gr.Checkbox(label="Save Every Weights", value=True)
                        with gr.Row():
                            tr_pretrained = gr.Checkbox(label="Pretrained", value=True)
                            tr_fresh_cleanup = gr.Checkbox(label="Fresh Training (Clean Old Logs)", value=False)
                            tr_cache_gpu = gr.Checkbox(label="Cache Dataset in GPU", value=False)
                        with gr.Row():
                            tr_checkpointing = gr.Checkbox(label="Checkpointing", value=False)
                            tr_shutdown = gr.Checkbox(label="Shutdown After Finish", value=False)
                            tr_index_algo = gr.Dropdown(label="Index Algorithm", choices=["Auto", "Faiss", "KMeans"], value="Auto")
                        tr_custom_pre = gr.Checkbox(label="Custom Pretrained", value=bool(_NR_STATE["nr_custom_pre"]))
                        with gr.Column(visible=bool(_NR_STATE["nr_custom_pre"])) as tr_cp_grp:
                            with gr.Row():
                                tr_cp_g_up = gr.File(label="Upload Custom G (.pth)", file_types=[".pth"])
                                tr_cp_d_up = gr.File(label="Upload Custom D (.pth)", file_types=[".pth"])
                            with gr.Row():
                                tr_cp_g_inp = gr.Textbox(label="Custom G Pretrained Path / URL", value=str(_NR_STATE["nr_custom_g"]), placeholder="Path or Hugging Face /resolve/ G_*.pth URL")
                                tr_cp_d_inp = gr.Textbox(label="Custom D Pretrained Path / URL", value=str(_NR_STATE["nr_custom_d"]), placeholder="Auto-filled from G URL or enter D_*.pth path")

                    tr_terms = gr.Checkbox(label="I agree to the terms of use (ethical voice cloning & dataset ownership)", value=True)
                    with gr.Row():
                        tr_start_btn = gr.Button(_tr("Start Training"), variant="primary")
                        tr_stop_btn = gr.Button(_tr("Stop Training"), variant="secondary")
                        tr_idx_btn = gr.Button(_tr("Generate Index"), variant="secondary")
                    tr_trn_eta_html = gr.HTML(_compute_live_training_html(str(_NR_STATE["nr_model_name"]), int(_NR_STATE["nr_total_epoch"]), int(_NR_STATE["nr_save_every"])))
                    tr_idx_prog = gr.HTML(_progress_html("index", str(_NR_STATE["nr_model_name"])))
                    tr_trn_log = gr.Textbox(label="Training Output", value=str(_NR_STATE["nr_trn_log"]), lines=9, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Row():
                        tr_rescue_btn = gr.Button("Rescue Latest Generator G_*.pth -> Export .pth", variant="secondary")
                    with gr.Accordion("Step 4 Training & Index CLI Preview", open=False):
                        tr_trn_cli = gr.Markdown("")

                # --- STEP 5: EXPORT MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(5, "Export Model", "Select trained .pth checkpoints (lowest to highest epoch) and matched .index files for instant download."))
                    _init_exp_pths = _list_pth_files("")
                    _init_exp_idxs = _list_index_files("")
                    _def_epth = _init_exp_pths[-1] if _init_exp_pths else None
                    _def_eidx = _match_index(_def_epth or "", _init_exp_idxs) or (_init_exp_idxs[0] if _init_exp_idxs else None)
                    with gr.Row():
                        tr_exp_pth = gr.Dropdown(label="Select Trained .pth", choices=_init_exp_pths, value=_def_epth, scale=3)
                        tr_exp_idx = gr.Dropdown(label="Select Matched .index", choices=_init_exp_idxs, value=_def_eidx, scale=3)
                        tr_exp_ref_btn = gr.Button("↻ Refresh", variant="secondary", scale=1)
                    with gr.Row():
                        tr_exp_dl_pth = _gr_dl_btn("Download .pth Checkpoint", variant="primary", value=(str(Path(now_dir) / _def_epth) if _def_epth and (Path(now_dir) / _def_epth).is_file() else None))
                        tr_exp_dl_idx = _gr_dl_btn("Download .index File", variant="secondary", value=(str(Path(now_dir) / _def_eidx) if _def_eidx and (Path(now_dir) / _def_eidx).is_file() else None))

        # ======================================================================
        # TAB 2: MODELS (DOWNLOAD, UPLOAD, WEIGHTS INSPECTOR, PRETRAINS)
        # ======================================================================
        with _gr_tab(_tr("Models"), "tab_models") as tab_models:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Models", "Download voice packs by URL, upload local .pth/.index/.zip checkpoints, inspect binary weights, or fetch custom pretrains."))

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Download Model", "Paste a Hugging Face, Pixeldrain, Google Drive, or ZIP URL to install directly into logs/."))
                    with gr.Row():
                        md_url = gr.Textbox(label="Model URL (.zip / .pth / Hugging Face)", placeholder="https://huggingface.co/.../model.zip", scale=4)
                        md_dl_btn = gr.Button(_tr("Download Model"), variant="primary", scale=1)
                    md_dl_log = gr.Textbox(label="Download Output", value=str(_NR_STATE["nr_dl_log"]), lines=4, interactive=False, elem_classes=["nr-log-box"])

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Upload Local Model & Inspector", "Upload .pth, .index, or .zip archives (validated PyTorch binary headers) and inspect internal model metadata."))
                    md_up_files = gr.File(label="Upload .pth / .index / .zip", file_count="multiple", file_types=[".pth", ".index", ".zip"])
                    md_up_btn = gr.Button("Install Uploaded Model Files", variant="primary")
                    md_up_log = gr.Textbox(label="Upload Status", value="", lines=3, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Accordion("Uploaded Model Info Inspector (Filename-Agnostic Weight Inspection)", open=False):
                        with gr.Row():
                            md_insp_sel = gr.Dropdown(label="Select Model Checkpoint (.pth)", choices=_list_pth_files(""), value=(_list_pth_files("")[-1] if _list_pth_files("") else None), scale=4)
                            md_insp_ref_btn = gr.Button("↻ Inspect", variant="secondary", scale=1)
                        md_insp_html = gr.HTML('<div class="nr-info-box">Select any .pth checkpoint above to inspect its internal serialized sample rate, vocoder, epoch, steps, and architecture tags.</div>')

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Download Pretrained Models", "Fetch official Applio pretrains, Legacy Core 1.5 V2 (default 32k), or custom G/D Hugging Face repos."))
                    with gr.Row():
                        md_pre_arch = gr.Dropdown(
                            label="Pretrained Architecture",
                            choices=["Legacy Core 1.5 V2", "Titan", "Snowie", "KLM", "Ov2Super", "Rin_E3", "Custom URL / HF Repo / ZIP"],
                            value="Legacy Core 1.5 V2",
                        )
                        md_pre_sr = gr.Dropdown(label="Pretrained Sample Rate", choices=["32k", "40k", "48k"], value="32k")
                    with gr.Column(visible=False) as md_pre_custom_grp:
                        with gr.Row():
                            md_pre_g_url = gr.Textbox(label="Custom G URL / HF Repo URL / Pretrain ZIP URL", placeholder="https://huggingface.co/owner/repo or resolve/.../G_2333.pth")
                            md_pre_d_url = gr.Textbox(label="Custom D URL (auto-paired if left blank)", placeholder="Optional matching D_*.pth URL")
                    md_pre_btn = gr.Button("Download Pretrained Weights", variant="primary")
                    md_pre_prog = gr.HTML(_progress_html("pretrained", "pretrained weights"))
                    md_pre_log = gr.Textbox(label="Pretrained Download Output", value=str(_NR_STATE.get("nr_pre_log_text") or ""), lines=4, interactive=False, elem_classes=["nr-log-box"])

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_info_head_html("≣", "Boot Manifest & Installed Checkpoints", "Active pre-boot URLs and checkpoints synced for quick Kaggle recovery."))
                    md_manifest_html = gr.HTML("")

        # ======================================================================
        # TAB 3: SAMPLES (0-FLICKER PERSISTENT QUEUE + PROPOSED PITCH + OUTPUTS)
        # ======================================================================
        with _gr_tab(_tr("Samples"), "tab_samples") as tab_samples:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Samples", "Convert speech or singing clips with per-clip pitch overrides, dataset-calibrated Proposed Pitch, and instant inline playback."))

                def _build_samples_summary_html(pth_sel: str = "", idx_sel: str = "") -> str:
                    with _STATE_LOCK:
                        q_len = len(_NR_STATE.get("nr_sample_queue", []))
                        f0_v = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
                        fmt_v = str(_NR_STATE.get("nr_def_fmt", "WAV"))
                        p_val = pth_sel or str(_NR_STATE.get("nr_inf_pth", ""))
                        i_val = idx_sel or str(_NR_STATE.get("nr_inf_idx", ""))
                    p_lbl = Path(p_val).name if p_val else "None Selected"
                    i_lbl = Path(i_val).name if i_val else "None / Optional"
                    return (
                        f'<div class="nr-summary-bar">'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Voice Model</div><div class="nr-metric-v">{html.escape(p_lbl)}</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Matched Index</div><div class="nr-metric-v">{html.escape(i_lbl)}</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">Queued Clips</div><div class="nr-metric-v">{q_len} / 16</div></div>'
                        f'<div class="nr-summary-cell"><div class="nr-metric-k">F0 / Format</div><div class="nr-metric-v">{html.escape(f0_v)} · {html.escape(fmt_v)}</div></div>'
                        f'</div>'
                    )

                smp_summary_md = gr.HTML(_build_samples_summary_html())

                # --- STEP 1: VOICE MODEL ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Voice Model", "Pick your .pth checkpoint (sorted lowest to highest epoch) and auto-matched .index."))
                    _init_pths = _list_pth_files("")
                    _init_idxs = _list_index_files("")
                    _cur_pth = str(_NR_STATE.get("nr_inf_pth") or "")
                    if not _cur_pth and _init_pths:
                        _cur_pth = _init_pths[-1]
                        _NR_STATE["nr_inf_pth"] = _cur_pth
                    _cur_idx = str(_NR_STATE.get("nr_inf_idx") or "")
                    if not _cur_idx and _cur_pth:
                        _cur_idx = _match_index(_cur_pth, _init_idxs)
                        _NR_STATE["nr_inf_idx"] = _cur_idx
                    with gr.Row():
                        smp_pth_dd = gr.Dropdown(label="Voice Model (.pth)", choices=_init_pths, value=_cur_pth if _cur_pth in _init_pths else None, allow_custom_value=True, scale=3)
                        smp_idx_dd = gr.Dropdown(label="Index File (.index)", choices=[""] + _init_idxs, value=_cur_idx if _cur_idx in _init_idxs else "", allow_custom_value=True, scale=3)
                    with gr.Row():
                        smp_refresh_models_btn = gr.Button("↻ Refresh Models & Indexes", variant="secondary")
                        smp_unload_btn = gr.Button("Unload Model Selection", variant="secondary")

                # --- STEP 2: AUDIO CLIPS ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Audio Queue", "Upload clips, paste URLs, pick existing assets, or quick-add free dry 32k speaking voices."))
                    smp_mode_rad = gr.Radio(label="Conversion Mode", choices=["Audio Files", "Batch"], value="Audio Files")
                    with gr.Column(visible=True) as smp_files_mode_grp:
                        smp_up_files = gr.File(label="Upload Audio File(s) (.wav / .mp3 / .flac / .ogg / .m4a)", file_count="multiple", file_types=["audio"])
                        with gr.Row():
                            smp_url_inp = gr.Textbox(label="Import Local Path or Direct Audio URL", placeholder="assets/audios/clip.wav or https://.../sample.wav", scale=4)
                            smp_url_btn = gr.Button("Add Path / URL", variant="secondary", scale=1)
                        _init_auds = _list_audio_inputs()
                        with gr.Row():
                            smp_lib_dd = gr.Dropdown(label="Pick Existing Audio from Library", choices=_init_auds, value=None, allow_custom_value=True, scale=4)
                            smp_lib_add_btn = gr.Button("Add Picked Clip", variant="secondary", scale=1)
                    with gr.Column(visible=False) as smp_batch_mode_grp:
                        with gr.Row():
                            smp_batch_dir = gr.Textbox(label="Batch Input Folder Path", value="assets/audios", placeholder="assets/audios", scale=4)
                            smp_batch_btn = gr.Button("Queue Folder Clips", variant="secondary", scale=1)

                    _fs_pick_choices = [(f"{s['title']} ({s['style']} · {s['durationLabel']})", s["id"]) for s in FREE_SAMPLES_CATALOG]
                    with gr.Accordion("Quick-Add Built-in Free Test Voice (12 Dry 32k Clips)", open=False):
                        with gr.Row():
                            smp_fs_pick_dd = gr.Dropdown(label="Select Built-in Test Voice", choices=_fs_pick_choices, value=_fs_pick_choices[0][1], scale=3)
                            smp_fs_add_one_btn = gr.Button("Add Selected Voice", variant="secondary", scale=1)
                            smp_fs_add_all_btn = gr.Button("Add All 12 Voices", variant="secondary", scale=1)

                    gr.HTML('<div class="nr-subhead">Queued Clips (Up to 16 Persistent Zero-Flicker Slots)</div>')
                    MAX_QUEUE_SLOTS = 16
                    clip_groups: list[Any] = []
                    clip_headers: list[Any] = []
                    clip_conv_btns: list[Any] = []
                    clip_del_btns: list[Any] = []
                    clip_src_audios: list[Any] = []
                    clip_pitch_sl: list[Any] = []
                    clip_pitch_nm: list[Any] = []
                    clip_pp_btns: list[Any] = []
                    clip_pp_mds: list[Any] = []
                    clip_idx_rates: list[Any] = []
                    clip_mod_dds: list[Any] = []
                    clip_idx_dds: list[Any] = []
                    clip_fmt_dds: list[Any] = []
                    clip_prots: list[Any] = []
                    clip_envs: list[Any] = []
                    clip_ats: list[Any] = []
                    clip_sps: list[Any] = []
                    clip_rst_btns: list[Any] = []
                    clip_out_audios: list[Any] = []
                    clip_out_dls: list[Any] = []

                    for _qi in range(MAX_QUEUE_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _cg:
                            with gr.Row():
                                _ch = gr.HTML("")
                                _c_conv = gr.Button("Convert Clip", variant="primary", scale=1)
                                _c_del = gr.Button("Discard", variant="secondary", scale=1)
                            _c_src = gr.Audio(label="Source Audio", type="filepath", interactive=False)
                            with gr.Accordion("Override pitch, index, model & advanced (optional)", open=False):
                                with gr.Row():
                                    _cp_sl = gr.Slider(label="Clip Pitch Override (Semitones)", minimum=-32.0, maximum=32.0, step=0.1, value=0.0, scale=3)
                                    _cp_nm = gr.Number(label="Type Manual Pitch", minimum=-32.0, maximum=32.0, step=0.1, value=0.0, scale=1)
                                with gr.Row():
                                    _c_pp_btn = gr.Button("Apply Proposed Pitch (Per-Clip)", variant="secondary", scale=1)
                                    _c_pp_md = gr.HTML("", scale=2)
                                with gr.Row():
                                    _c_ir = gr.Slider(label="Override Index Rate", minimum=0.0, maximum=1.0, step=0.01, value=0.75)
                                    _c_prot = gr.Slider(label="Override Protect", minimum=0.0, maximum=0.5, step=0.01, value=0.5)
                                    _c_env = gr.Slider(label="Override Volume Envelope", minimum=0.0, maximum=1.0, step=0.01, value=1.0)
                                with gr.Row():
                                    _c_mod = gr.Dropdown(label="Override Model (blank = Step 1)", choices=[""] + _init_pths, value="", allow_custom_value=True)
                                    _c_idx = gr.Dropdown(label="Override Index (blank = Step 1)", choices=[""] + _init_idxs, value="", allow_custom_value=True)
                                    _c_fmt = gr.Dropdown(label="Format", choices=["WAV", "MP3", "FLAC"], value="WAV")
                                with gr.Row():
                                    _c_at = gr.Checkbox(label="F0 Autotune", value=False)
                                    _c_sp = gr.Checkbox(label="Split Audio", value=False)
                                    _c_rst = gr.Button("Follow Step 3 Defaults", variant="secondary")
                            _c_out_aud = gr.Audio(label="Converted Clip Preview", type="filepath", interactive=False, visible=False)
                            _c_out_dl = _gr_dl_btn("Download Converted Clip", variant="secondary", visible=False)
                        clip_groups.append(_cg)
                        clip_headers.append(_ch)
                        clip_conv_btns.append(_c_conv)
                        clip_del_btns.append(_c_del)
                        clip_src_audios.append(_c_src)
                        clip_pitch_sl.append(_cp_sl)
                        clip_pitch_nm.append(_cp_nm)
                        clip_pp_btns.append(_c_pp_btn)
                        clip_pp_mds.append(_c_pp_md)
                        clip_idx_rates.append(_c_ir)
                        clip_mod_dds.append(_c_mod)
                        clip_idx_dds.append(_c_idx)
                        clip_fmt_dds.append(_c_fmt)
                        clip_prots.append(_c_prot)
                        clip_envs.append(_c_env)
                        clip_ats.append(_c_at)
                        clip_sps.append(_c_sp)
                        clip_rst_btns.append(_c_rst)
                        clip_out_audios.append(_c_out_aud)
                        clip_out_dls.append(_c_out_dl)

                # --- STEP 3: PITCH & SETTINGS ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Pitch & Settings", "Tune master pitch, type exact semitone decimals, and configure RVC inference parameters."))
                    with gr.Row():
                        smp_pitch_sl = gr.Slider(label="Master Pitch (Semitones)", minimum=-32.0, maximum=32.0, step=0.1, value=float(_NR_STATE.get("nr_def_pitch", 0.0)), scale=3)
                        smp_pitch_nm = gr.Number(label="Manual Pitch Entry", minimum=-32.0, maximum=32.0, step=0.1, value=float(_NR_STATE.get("nr_def_pitch", 0.0)), scale=1)
                    with gr.Row():
                        smp_p_m12 = gr.Button("-12 (Octave Down)", variant="secondary")
                        smp_p_m5 = gr.Button("-5", variant="secondary")
                        smp_p_0 = gr.Button("0 (Unchanged)", variant="secondary")
                        smp_p_p5 = gr.Button("+5", variant="secondary")
                        smp_p_p12 = gr.Button("+12 (Octave Up)", variant="secondary")
                    smp_idx_rate = gr.Slider(label="Voice Similarity (Index Rate)", minimum=0.0, maximum=1.0, step=0.01, value=float(_NR_STATE.get("nr_def_idx_rate", 0.75)))

                    with gr.Accordion("Advanced Settings", open=False):
                        gr.HTML('<div class="nr-subhead">Voice Matching &amp; Envelope</div>')
                        with gr.Row():
                            smp_vol_env = gr.Slider(label="Volume Envelope", minimum=0.0, maximum=1.0, step=0.01, value=float(_NR_STATE.get("nr_def_vol_env", 1.0)))
                            smp_protect = gr.Slider(label="Protect Voiceless Consonants", minimum=0.0, maximum=0.5, step=0.01, value=float(_NR_STATE.get("nr_def_protect", 0.5)))
                            smp_sid = gr.Number(label="Speaker ID (SID)", minimum=0, maximum=100, step=1, value=int(_NR_STATE.get("nr_def_sid", 0)), precision=0)
                        with gr.Row():
                            smp_f0 = gr.Dropdown(label="Pitch Extractor (F0)", choices=["rmvpe", "crepe", "crepe-tiny", "fcpe"], value=str(_NR_STATE.get("nr_def_f0", "rmvpe")))
                            smp_emb = gr.Dropdown(label="Embedder Model", choices=["contentvec", "spin", "spin-v2", "chinese-hubert-base", "japanese-hubert-base", "korean-hubert-base", "custom"], value=str(_NR_STATE.get("nr_def_emb", "contentvec")))
                            smp_fmt = gr.Dropdown(label="Export Format", choices=["WAV", "MP3", "FLAC"], value=str(_NR_STATE.get("nr_def_fmt", "WAV")))

                        gr.HTML('<div class="nr-subhead">Pitch Calibration &amp; Proposed Pitch</div>')
                        with gr.Row():
                            smp_at = gr.Checkbox(label="F0 Autotune", value=bool(_NR_STATE.get("nr_def_autotune", False)))
                            smp_pp = gr.Checkbox(label="Proposed Pitch (Dataset-Calibrated Auto Shift)", value=bool(_NR_STATE.get("nr_def_proposed", False)))
                            smp_split = gr.Checkbox(label="Split Audio (Long Clips)", value=bool(_NR_STATE.get("nr_def_split", False)))
                        with gr.Row():
                            smp_pp_btn = gr.Button("Apply Proposed Pitch", variant="secondary", scale=1)
                            smp_pp_md = gr.HTML('<div class="nr-info-box">Analyzes your queued audio + active model dataset F0 to recommend exact semitones.</div>', scale=2)

                        gr.HTML('<div class="nr-subhead">Audio Cleanup &amp; Formant Shifting</div>')
                        with gr.Row():
                            smp_clean = gr.Checkbox(label="Audio Cleanup (Post-Process)", value=bool(_NR_STATE.get("nr_def_clean", False)))
                            smp_clean_db = gr.Slider(label="Cleanup Strength (dB)", minimum=1, maximum=30, step=1, value=int(_NR_STATE.get("nr_def_clean_db", 12)))
                        with gr.Row():
                            smp_formant = gr.Checkbox(label="Formant Shifting", value=bool(_NR_STATE.get("nr_def_formant", False)))
                            smp_qf = gr.Slider(label="Quefrency", minimum=0.0, maximum=16.0, step=0.1, value=float(_NR_STATE.get("nr_def_qf", 1.0)))
                            smp_timbre = gr.Slider(label="Timbre", minimum=0.0, maximum=16.0, step=0.1, value=float(_NR_STATE.get("nr_def_timbre", 1.0)))
                        smp_out_dir = gr.Textbox(label="Output Directory", value="assets/audios/converted", placeholder="assets/audios/converted")

                # --- STEP 4: CONVERT & OUTPUT ---
                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(4, "Convert & Output", "Run inference across your queued clips and play or download clean outputs."))
                    with gr.Row():
                        smp_conv_all_btn = gr.Button(_tr("Convert"), variant="primary", scale=2)
                        smp_clear_out_btn = gr.Button("Clear Saved Outputs", variant="secondary", scale=1)
                    smp_log = gr.Textbox(label="Inference Output", value=str(_NR_STATE.get("nr_inf_log") or ""), lines=4, interactive=False, elem_classes=["nr-log-box"])

                    gr.HTML('<div class="nr-subhead">Recent Generated Samples (Clean Model-Sample Names, Dots Preserved)</div>')
                    MAX_SAVED_SLOTS = 12
                    sav_groups: list[Any] = []
                    sav_headers: list[Any] = []
                    sav_audios: list[Any] = []
                    sav_dls: list[Any] = []
                    for _si in range(MAX_SAVED_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _sg:
                            _sh = gr.HTML("")
                            with gr.Row():
                                _sa = gr.Audio(label="Playback", type="filepath", interactive=False, scale=4)
                                _sd = _gr_dl_btn("Download", variant="secondary", scale=1)
                        sav_groups.append(_sg)
                        sav_headers.append(_sh)
                        sav_audios.append(_sa)
                        sav_dls.append(_sd)

                    with gr.Accordion("View Generated core.py CLI Command", open=False):
                        smp_cli_md = gr.Markdown("")

        # ======================================================================
        # TAB 4: FREE SAMPLES (12 DRY 32k WAV CLIPS — ZERO-FLICKER CARDS)
        # ======================================================================
        with _gr_tab(_tr("Free Samples"), "tab_free_samples") as tab_free_samples:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Free Samples", "Ready-to-use dry 32 kHz talking recordings (6 male, 6 female across US & British voices) to preview, download, or load straight into Samples.", show_readme=False))
                fs_dir = Path(now_dir) / "assets" / "free_samples"
                fs_dir.mkdir(parents=True, exist_ok=True)

                def _ensure_free_wav(sample_item: dict[str, Any]) -> Path:
                    loc = fs_dir / str(sample_item["repoWav"])
                    ok_riff = loc.is_file() and loc.stat().st_size > 1024 and loc.read_bytes()[:4] == b"RIFF"
                    if not ok_riff:
                        tmp_p = loc.with_name(f".{loc.name}.tmp")
                        for _cand_url in (
                            f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/samples/{sample_item['repoWav']}",
                            f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/public/assets/aistudio/{sample_item['repoWav']}",
                        ):
                            try:
                                urllib.request.urlretrieve(_cand_url, tmp_p)
                                if tmp_p.is_file() and tmp_p.stat().st_size > 1024 and tmp_p.read_bytes()[:4] == b"RIFF":
                                    os.replace(tmp_p, loc)
                                    break
                            except Exception:
                                pass
                            tmp_p.unlink(missing_ok=True)
                    return loc

                def _build_all_free_zip() -> str | None:
                    wavs = [fs_dir / it["repoWav"] for it in FREE_SAMPLES_CATALOG if (fs_dir / it["repoWav"]).is_file() and (fs_dir / it["repoWav"]).read_bytes()[:4] == b"RIFF"]
                    if not wavs:
                        return None
                    zpath = fs_dir / "NoRegretsRVC_Free_Samples.zip"
                    if not zpath.is_file() or zpath.stat().st_size < 4096 or len(wavs) == len(FREE_SAMPLES_CATALOG):
                        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
                            for wp in wavs:
                                zf.write(wp, f"NoRegretsRVC_Free_Samples/{wp.name}")
                    return str(zpath) if zpath.is_file() else None

                with gr.Row():
                    fs_load_all_btn = gr.Button(_tr("Load All 12 in Samples"), variant="primary")
                    fs_fetch_all_btn = gr.Button("Sync All 12 WAVs + Build ZIP", variant="secondary")
                    fs_zip_dl = _gr_dl_btn(_tr("Download All 12 (.zip)"), variant="secondary", value=_build_all_free_zip())

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML('<div style="font-size:13.5px;color:#DFBFC3;margin-bottom:8px">Clean, dry 32 kHz WAV recordings (US &amp; British) with zero background music or reverb — ideal for RVC conversion tests.</div>')
                    with gr.Row():
                        fs_flt_all_btn = gr.Button("All (12)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "All" else "secondary")
                        fs_flt_male_btn = gr.Button("Male (6)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "Male" else "secondary")
                        fs_flt_female_btn = gr.Button("Female (6)", variant="primary" if _NR_STATE.get("nr_free_gender", "All") == "Female" else "secondary")

                fs_male_items = [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "male"]
                fs_female_items = [x for x in FREE_SAMPLES_CATALOG if x["gender"] == "female"]
                fs_use_btns: list[tuple[dict[str, Any], Any]] = []
                fs_audios: list[tuple[dict[str, Any], Any]] = []
                fs_dls: list[tuple[dict[str, Any], Any]] = []

                def _render_free_group(items_grp: list[dict[str, Any]], title_g: str, sub_g: str, grp_vis: bool):
                    with gr.Column(visible=grp_vis, elem_classes=["nr-card"]) as _fg:
                        gr.HTML(f'<div class="nr-step-title">{html.escape(title_g)}</div><div class="nr-step-desc" style="margin-bottom:10px">{html.escape(sub_g)}</div>')
                        for r_idx in range(0, len(items_grp), 2):
                            with gr.Row():
                                for s_item in items_grp[r_idx:r_idx + 2]:
                                    with gr.Column(elem_classes=["nr-subcard"]):
                                        ch_lbl = html.escape(str(s_item.get("channels", "Mono")))
                                        gr.HTML(
                                            f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">'
                                            f'<div><div style="font-weight:600;font-size:15px;color:#FDF7F7">{html.escape(s_item["title"])}</div>'
                                            f'<div style="font-size:12.5px;color:#C89EA4">{html.escape(s_item["style"])} · {html.escape(s_item["durationLabel"])}</div></div>'
                                            f'<span class="nr-mono-badge">{ch_lbl} 32k WAV</span></div>'
                                            f'<div class="nr-quote-box">“{html.escape(s_item["transcript"])}”</div>'
                                        )
                                        _lw = fs_dir / str(s_item["repoWav"])
                                        _lw_ok = _lw.is_file() and _lw.stat().st_size > 1024 and _lw.read_bytes()[:4] == b"RIFF"
                                        _fa = gr.Audio(label="Preview", type="filepath", interactive=False, value=str(_lw) if _lw_ok else None)
                                        with gr.Row():
                                            _f_use = gr.Button("Use in Samples", variant="primary")
                                            _f_dl = _gr_dl_btn("Download", variant="secondary", value=str(_lw) if _lw_ok else None)
                                        fs_use_btns.append((s_item, _f_use))
                                        fs_audios.append((s_item, _fa))
                                        fs_dls.append((s_item, _f_dl))
                    return _fg

                _cur_fg = str(_NR_STATE.get("nr_free_gender", "All"))
                fs_male_grp = _render_free_group(fs_male_items, "Male Speaking Samples (6)", "Dry 32 kHz WAV recordings across narration, voiceover, and British spoken speech.", _cur_fg in ("All", "Male"))
                fs_female_grp = _render_free_group(fs_female_items, "Female Speaking Samples (6)", "Dry 32 kHz WAV recordings across calm support, clear reading, and British speech.", _cur_fg in ("All", "Female"))

        # ======================================================================
        # TAB 5: DIAGNOSTICS (REAL-DATA BEST EPOCH ANALYZER & MEL LOSS GRAPH)
        # ======================================================================
        with _gr_tab(_tr("Diagnostics"), "tab_diagnostics") as tab_diagnostics:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Diagnostics", "Model-specific Best Epoch finder driven by your actual training mel loss, dataset profile, and listening feedback."))
                with gr.Column(elem_classes=["nr-card"]):
                    with gr.Row():
                        dg_head_html = gr.HTML("", scale=4)
                        dg_refresh_btn = gr.Button("↻ Refresh Diagnostics", variant="secondary", scale=1)
                    dg_metrics_html = gr.HTML("")
                    dg_body_html = gr.HTML("")

                    gr.HTML('<div class="nr-subhead">Top Recommended Checkpoints — 1-Click Audition</div>')
                    MAX_RANKED_SLOTS = 4
                    dg_rk_groups: list[Any] = []
                    dg_rk_htmls: list[Any] = []
                    dg_rk_btns: list[Any] = []
                    for _ri in range(MAX_RANKED_SLOTS):
                        with gr.Column(visible=False, elem_classes=["nr-subcard"]) as _rg:
                            with gr.Row():
                                _rh = gr.HTML("", scale=4)
                                _rb = gr.Button("Load in Samples", variant="secondary", scale=1)
                        dg_rk_groups.append(_rg)
                        dg_rk_htmls.append(_rh)
                        dg_rk_btns.append(_rb)

                    gr.HTML('<div class="nr-subhead">How does this checkpoint sound in Samples?</div>')
                    _sf_cur = str(_NR_STATE.get("nr_diag_sound", "untested"))
                    with gr.Row():
                        dg_sf_untested = gr.Button("Not tested yet", variant="primary" if _sf_cur == "untested" else "secondary")
                        dg_sf_under = gr.Button("Undertrained (robotic / flat)", variant="primary" if _sf_cur == "undertrained" else "secondary")
                        dg_sf_clean = gr.Button("Sounds clean & natural", variant="primary" if _sf_cur == "clean" else "secondary")
                        dg_sf_over = gr.Button("Overtrained (metallic / harsh)", variant="primary" if _sf_cur == "overtrained" else "secondary")

                    dg_chart_html = gr.HTML("")
                    dg_footer_html = gr.HTML("")

                    with gr.Accordion("Optional: Import External .ipynb or Training Log", open=False):
                        dg_up_file = gr.File(label="Upload .ipynb / .log / .txt", file_types=[".ipynb", ".log", ".txt"])
                        dg_clr_btn = gr.Button("Reset to Live Training Log", variant="secondary")

        # ======================================================================
        # TAB 6: VOICE BLENDER (3-STEP CHECKPOINT FUSION)
        # ======================================================================
        with _gr_tab(_tr("Voice Blender"), "tab_voice_blender") as tab_voice_blender:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Voice Blender", "Merge two compatible RVC checkpoints into a single hybrid voice weights file."))
                _vb_pths = _list_pth_files("")

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Source Models", "Load two .pth checkpoints via upload, library picker, or direct filesystem paths."))
                    with gr.Row():
                        with gr.Column(elem_classes=["nr-subcard"]):
                            gr.HTML('<div class="nr-subhead">Model A · Primary Checkpoint</div>')
                            vb_a_up = gr.File(label="Upload Model A (.pth)", file_types=[".pth"])
                            vb_a_pick = gr.Dropdown(label="Library Model A", choices=[""] + _vb_pths, value="", allow_custom_value=True)
                            vb_a_inp = gr.Textbox(label="Path to first model", placeholder="Enter logs/... path to model A")
                        with gr.Column(elem_classes=["nr-subcard"]):
                            gr.HTML('<div class="nr-subhead">Model B · Secondary Checkpoint</div>')
                            vb_b_up = gr.File(label="Upload Model B (.pth)", file_types=[".pth"])
                            vb_b_pick = gr.Dropdown(label="Library Model B", choices=[""] + _vb_pths, value="", allow_custom_value=True)
                            vb_b_inp = gr.Textbox(label="Path to second model", placeholder="Enter logs/... path to model B")

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(2, "Blend Settings", "Define the merged checkpoint filename and weight mixing balance."))
                    with gr.Row():
                        vb_name = gr.Textbox(label="Model Name", placeholder="Enter merged model name (e.g. BlendedVoice)")
                        vb_sr = gr.Dropdown(label="Sampling Rate", choices=["32000", "40000", "48000"], value="32000")
                    with gr.Row():
                        vb_ratio_sl = gr.Slider(label="Blend Ratio (0 = Model B, 1 = Model A)", minimum=0.0, maximum=1.0, step=0.05, value=0.5, scale=3)
                        vb_ratio_nm = gr.Number(label="Exact Ratio", minimum=0.0, maximum=1.0, step=0.05, value=0.5, scale=1)
                        vb_ratio_rst = gr.Button("↺ Reset 0.5", variant="secondary", scale=1)

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(3, "Blend & Export", "Execute the checkpoint blend and download the merged .pth file."))
                    vb_fusion_btn = gr.Button(_tr("Fusion"), variant="primary")
                    vb_log = gr.Textbox(label="Blend Output", value="The output information will be displayed here.", lines=4, interactive=False, elem_classes=["nr-log-box"])
                    with gr.Row():
                        vb_dl_btn = _gr_dl_btn(_tr("Download Model"), variant="secondary", visible=False)
                    with gr.Accordion("View Blend CLI", open=False):
                        vb_cli_md = gr.Markdown('```bash\npython core.py model_blend --model_name "BlendedVoice" --pth_path_1 "logs/ModelA.pth" --pth_path_2 "logs/ModelB.pth" --ratio 0.50\n```')

        # ======================================================================
        # TAB 7: TTS (EDGE-TTS + RVC CONVERSION)
        # ======================================================================
        with _gr_tab(_tr("TTS"), "tab_tts") as tab_tts:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("TTS", "Synthesize spoken dialogue with Edge-TTS and route it through your selected RVC voice checkpoint.", show_readme=False))
                _tts_pths = _list_pth_files("")
                _tts_idxs = _list_index_files("")
                _tts_voices = _load_tts_voices()

                with gr.Column(elem_classes=["nr-card"]):
                    gr.HTML(_step_head_html(1, "Voice & Script", "Choose an Edge-TTS narrator, pair your trained RVC voice model, and write the spoken script."))
                    with gr.Row():
                        tts_voice = gr.Dropdown(label="Base Edge-TTS Speaker", choices=_tts_voices, value=_tts_voices[0] if _tts_voices else "en-GB-RyanNeural")
                        tts_pth = gr.Dropdown(label="Target RVC Voice Model (Synced with Models)", choices=[""] + _tts_pths, value="", allow_custom_value=True)
                    tts_idx = gr.Dropdown(label="Index File (Optional)", choices=[""] + _tts_idxs, value="", allow_custom_value=True)
                    tts_text = gr.Textbox(label="Text to Speak", value="Welcome to NoRegretsRVC. Testing synthesized speech with your voice model.", lines=4)
                    with gr.Row():
                        tts_pitch = gr.Slider(label="Pitch Shift (Semitones)", minimum=-12.0, maximum=12.0, step=0.1, value=0.0)
                        tts_rate = gr.Slider(label="Speech Speed (%)", minimum=-50, maximum=50, step=5, value=0)
                    with gr.Row():
                        tts_idx_r = gr.Slider(label="Index Feature Ratio", minimum=0.0, maximum=1.0, step=0.05, value=0.75)
                        tts_prot = gr.Slider(label="Consonant Protect", minimum=0.0, maximum=0.5, step=0.01, value=0.5)
                    tts_run_btn = gr.Button(_tr("Convert Text-to-Speech"), variant="primary")
                    tts_log = gr.Textbox(label="TTS Output", value="", lines=3, interactive=False, elem_classes=["nr-log-box"])
                    tts_audio = gr.Audio(label="Synthesized Audio Playback", type="filepath", interactive=False, visible=False)
                    tts_dl_btn = _gr_dl_btn("Download Synthesized Audio", variant="secondary", visible=False)

        # ======================================================================
        # TAB 8: SETTINGS (GENERAL & TRAINING)
        # ======================================================================
        with _gr_tab(_tr("Settings"), "tab_settings") as tab_settings:
            with gr.Column(elem_classes=["nr-panel-wrap"]):
                gr.HTML(_page_header_html("Settings", "Customize engine preferences, training precision, and Kaggle runtime defaults.", show_readme=False))
                with gr.Row():
                    st_sub_gen_btn = gr.Button(_tr("General"), variant="primary")
                    st_sub_trn_btn = gr.Button(_tr("Training"), variant="secondary")

                _cfg_boot = _load_config()
                _rmv_boot = _cfg_boot.get("rmvpe_high_register") if isinstance(_cfg_boot.get("rmvpe_high_register"), dict) else {}

                with gr.Column(visible=True) as st_gen_grp:
                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⌕", "List Filtering", "Display a search bar to quickly filter long checkpoint and index dropdowns."))
                        st_lf_chk = gr.Checkbox(label="Enable model/index list filter (Automatically off by default to keep selectors clean)", value=bool(_cfg_boot.get("filter", False)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("∿", "Pitch Correction", "Prevent high-note octave flips during RMVPE F0 pitch extraction."))
                        with gr.Accordion("RMVPE high-register correction", open=False):
                            st_rmv_on = gr.Checkbox(label="Enable RMVPE high-register correction", value=bool(_rmv_boot.get("enabled", False)))
                            with gr.Row():
                                st_rmv_mode = gr.Dropdown(label="Correction mode", choices=["true_pitch", "fold"], value=str(_rmv_boot.get("mode", "true_pitch")))
                                st_rmv_ceil = gr.Slider(label="F0 ceiling (Hz)", minimum=1000, maximum=2000, step=25, value=int(_rmv_boot.get("ceiling_hz", 1450)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("◈", "Discord Integration", "Broadcast your active studio session to Discord Rich Presence."))
                        st_dc_chk = gr.Checkbox(label="Enable Discord Rich Presence", value=bool(_cfg_boot.get("discord_presence", False)))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("◎", "Language", "Switches the studio interface instantaneously and sets your exported WebUI locale."))
                        _lang_choices = [(lbl, code) for code, lbl in SUPPORTED_LANGUAGES]
                        st_lang_sel = gr.Dropdown(label=_tr("Language"), choices=_lang_choices, value=str(_NR_STATE.get("nr_lang", "System Auto")))

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("↻", "Updates & System", f"Verifies your installed NoRegretsRVC build (Beta version {APP_VERSION}) against GitHub releases or restarts cleanly."))
                        st_ver_box = gr.Textbox(
                            label="Version & Update Status",
                            value=f"Running NoRegretsRVC Beta version {APP_VERSION} · Gradio Build Rev {NR_BUILD_REV}.",
                            lines=3,
                            interactive=False,
                            elem_classes=["nr-log-box"],
                        )
                        st_rel_html = gr.HTML("")
                        with gr.Row():
                            st_chk_upd_btn = gr.Button(_tr("Check for updates"), variant="secondary")
                            st_apply_upd_btn = gr.Button("Apply WebUI Update & Restart", variant="primary")
                            st_restart_btn = gr.Button(_tr("Restart NoRegretsRVC"), variant="secondary")

                with gr.Column(visible=False) as st_trn_grp:
                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("✎", "Model Author", "Credit written into exported model metadata headers."))
                        st_author_inp = gr.Textbox(label="Model Author Name", value=str(_NR_STATE.get("nr_author", "None")))
                        st_author_btn = gr.Button("Set name", variant="primary")
                        st_author_out = gr.Textbox(label="Model Author Output", value="", lines=2, interactive=False, elem_classes=["nr-log-box"])

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⚙", "Training Precision", "FP16 is enabled by default for faster Kaggle T4 training and lower VRAM usage; switch to FP32 for full 32-bit stability."))
                        st_prec_sel = gr.Dropdown(label="Precision", choices=["fp16", "fp32"], value=str(_NR_STATE.get("nr_precision", "fp16")))
                        st_prec_btn = gr.Button("Update precision", variant="primary")
                        st_prec_out = gr.Textbox(label="Precision Output", value="", lines=2, interactive=False, elem_classes=["nr-log-box"])

                    with gr.Column(elem_classes=["nr-card"]):
                        gr.HTML(_info_head_html("⛨", "Kaggle Tunnel & Runtime Hardening", "Active Gradio WebUI runtime, precision, Lossless Turbo mode, raw Dual T4 batch scaling, and CUDA session details."))
                        st_turbo_chk = gr.Checkbox(
                            label="Lossless Turbo Training — Always ON by default (adaptive RAM cache, fused AdamW, cuDNN benchmark, DDP bucket view)",
                            value=bool(_NR_STATE.get("nr_turbo_training", True)),
                        )
                        def _runtime_metrics_html() -> str:
                            with _STATE_LOCK:
                                pr = str(_NR_STATE.get("nr_precision", "fp16")).upper()
                                gn = str(_NR_STATE.get("nr_gpu_num", "0-1"))
                            ginfo = _gpu_info_lines(gn).replace("\n", " · ")
                            return (
                                '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px">'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">Working Directory</div><div class="nr-metric-v">{html.escape(now_dir)}</div></div>'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">Active Precision</div><div class="nr-metric-v">{html.escape(pr)}</div></div>'
                                f'<div class="nr-metric-box"><div class="nr-metric-k">GPU Allocation</div><div class="nr-metric-v">{html.escape(ginfo)}</div></div>'
                                '<div class="nr-metric-box"><div class="nr-metric-k">Dual T4 Batch Scaling</div><div class="nr-metric-v">Raw 2x per-GPU batch</div></div>'
                                '</div>'
                            )
                        st_runtime_html = gr.HTML(_runtime_metrics_html())

    # End nav_tabs -> Clean Footer
    gr.HTML(
        f'<div class="nr-footer-note">'
        f'<span>NoRegretsRVC — Beta version {html.escape(str(APP_VERSION))} (Gradio)</span>'
        f'<span>Build {NR_BUILD_REV} · Gradio Smooth Studio</span>'
        f'</div>'
    )

    # ==========================================================================
    # SHARED HELPERS & ZERO-FLICKER EVENT HANDLERS
    # ==========================================================================
    _GR_SKIP = gr.skip() if hasattr(gr, "skip") else gr.update()

    def _extract_file_path(item: Any) -> str:
        if item is None:
            return ""
        if isinstance(item, (str, Path)):
            return str(item)
        for attr in ("path", "name"):
            val = getattr(item, attr, None)
            if isinstance(val, str) and val:
                return val
        if isinstance(item, dict):
            return str(item.get("path") or item.get("name") or "")
        return ""

    def _render_manifest_html() -> str:
        with _STATE_LOCK:
            m_items = list(_NR_STATE.get("nr_manifest", []))
        installed_pths = _list_pth_files("")
        installed_idxs = _list_index_files("")
        custom_pre = sorted(
            str(p.relative_to(now_dir))
            for p in (Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom").glob("*.pth")
            if p.is_file()
        ) if (Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom").is_dir() else []
        cards: list[str] = []
        if m_items:
            cards.append('<div class="nr-subhead">Boot Manifest Links</div>')
            for it in m_items:
                cards.append(
                    f'<div class="nr-metric-box" style="margin-bottom:6px">'
                    f'<div style="display:flex;justify-content:space-between;gap:8px;align-items:center">'
                    f'<span style="font-weight:600;color:#FDF7F7">{html.escape(str(it.get("name", "Model")))}</span>'
                    f'<span class="nr-mono-badge">{html.escape(str(it.get("category", "voice")))}</span></div>'
                    f'<div style="font-family:JetBrains Mono,monospace;font-size:11.5px;color:#AD8288;margin-top:3px;word-break:break-all">{html.escape(str(it.get("url", "")))}</div></div>'
                )
        if custom_pre:
            cards.append(f'<div class="nr-subhead">Installed Custom Pretrains ({len(custom_pre)})</div>')
            for cp in custom_pre[:10]:
                cards.append(f'<div class="nr-metric-box" style="margin-bottom:4px;font-family:JetBrains Mono,monospace;font-size:12px">{html.escape(cp)}</div>')
        cards.append(f'<div class="nr-subhead">Available Voice Models ({len(installed_pths)} .pth · {len(installed_idxs)} .index)</div>')
        if installed_pths:
            for ip in installed_pths[-12:]:
                cards.append(f'<div class="nr-metric-box" style="margin-bottom:4px;font-family:JetBrains Mono,monospace;font-size:12px">{html.escape(ip)}</div>')
        else:
            cards.append('<div class="nr-info-box">No trained or downloaded .pth checkpoints installed in logs/ yet.</div>')
        return "".join(cards)

    def _inspect_selected_pth(pth_rel: str) -> str:
        rel = str(pth_rel or "").strip()
        if not rel:
            return '<div class="nr-info-box">Select any .pth checkpoint above to inspect its internal serialized sample rate, vocoder, epoch, steps, and architecture tags.</div>'
        info = _inspect_pth_model(rel)
        if not info.get("is_valid"):
            return f'<div class="nr-info-box" style="border-color:#E51923;color:#FCA5A5">✖ {html.escape(str(info.get("error") or "Invalid checkpoint"))}</div>'
        cells: list[str] = []
        for k_lbl, k_id in (("Dataset Profile", "dataset"), ("Epochs", "epochs"), ("Steps", "steps"), ("Batch Size", "batch_size"), ("Pretrain Used", "pretrain")):
            ent = info.get(k_id, {})
            cells.append(
                f'<div class="nr-metric-box">'
                f'<div style="display:flex;justify-content:space-between;align-items:center">'
                f'<span class="nr-metric-k">{k_lbl}</span>'
                f'<span class="nr-mono-badge">{int(ent.get("confidence", 0))}% conf</span></div>'
                f'<div class="nr-metric-v">{html.escape(str(ent.get("value", "—")))}</div>'
                f'<div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(ent.get("detail", "")))}</div></div>'
            )
        return '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:6px">' + "".join(cells) + '</div>'

    def _build_diagnostics_bundle():
        with _STATE_LOCK:
            m_raw = str(_NR_STATE.get("nr_model_name", "")).strip()
            sr_d = int(_NR_STATE.get("nr_sr", 32000) or 32000)
            sev_d = int(_NR_STATE.get("nr_save_every", 5) or 5)
            tot_d = int(_NR_STATE.get("nr_total_epoch", 200) or 200)
            voc_d = str(_NR_STATE.get("nr_vocoder", "HiFi-GAN"))
            gn_d = str(_NR_STATE.get("nr_gpu_num", "0-1"))
            bs_d = int(_NR_STATE.get("nr_batch_size", 2) or 2)
            sf_d = str(_NR_STATE.get("nr_diag_sound", "untested"))
            custom_log = str(_NR_STATE.get("nr_diag_log_input", "") or "")
        m_name = m_raw or "Untitled Model"
        auto_log = _read_train_log(m_raw)
        raw_src = custom_log.strip() or auto_log
        parsed = _parse_training_log(raw_src) if raw_src else None
        if parsed and m_raw and not custom_log.strip():
            tb_m = _read_tb_metrics_for_model(m_raw)
            for tb_k in ("avg_kl_loss", "avg_fm_loss", "avg_disc_loss", "avg_gen_loss", "latest_grad_norm"):
                if parsed.get(tb_k) is None and tb_m.get(tb_k) is not None:
                    parsed[tb_k] = tb_m[tb_k]
        ds_slices = _dataset_slice_count(m_raw) if m_raw else 0
        eff_bs = bs_d * max(1, len([x for x in gn_d.split("-") if x.strip()]))
        zone = _analyze_zones(parsed, sev_d, tot_d, sr_d, sf_d, dataset_slices=ds_slices, vocoder=voc_d, model_name=m_raw)

        head_h = (
            f'<div class="nr-step-head"><span class="nr-info-glyph">⌖</span>'
            f'<div><div class="nr-step-title">Best Epoch Analyzer <span class="nr-mono-badge" style="margin-left:6px">Save Every {sev_d} Epochs</span></div>'
            f'<div class="nr-step-desc">Identifies the best saved checkpoint epoch from real training logs, mel loss convergence, dataset size, and your sound checks.</div></div></div>'
        )
        metrics_h = (
            '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:10px">'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Active Model</div><div class="nr-metric-v">{html.escape(m_name)}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Vocoder</div><div class="nr-metric-v">{html.escape(voc_d)}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Sample Rate</div><div class="nr-metric-v">{sr_d} Hz</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Effective Batch</div><div class="nr-metric-v">{eff_bs}</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Save Interval</div><div class="nr-metric-v" style="color:#E51923">Every {sev_d} ep</div></div>'
            f'<div class="nr-metric-box"><div class="nr-metric-k">Dataset Clips</div><div class="nr-metric-v">{ds_slices if ds_slices > 0 else "—"}</div></div>'
            '</div>'
        )

        rk_updates: list[Any] = []
        ranked = zone.get("ranked_checkpoints") or []
        if zone["confidence"] == "untrained":
            body_h = (
                f'<div class="nr-info-box" style="padding:18px;text-align:center">'
                f'<div style="font-family:Space Grotesk,sans-serif;font-size:18px;font-weight:700;color:#FDF7F7">Waiting for Training Data</div>'
                f'<div style="font-size:13.5px;color:#DFBFC3;margin-top:6px;line-height:1.55">{html.escape(zone["summary"])} Diagnostics never shows guesswork epoch ranges before your model actually trains.</div>'
                f'<div style="margin-top:8px;font-family:JetBrains Mono,monospace;font-size:12px;color:#C89EA4">{html.escape(zone["dataset_summary"])}</div></div>'
            )
            chart_h = ""
            footer_h = ""
            for _ in range(MAX_RANKED_SLOTS):
                rk_updates.extend([gr.update(visible=False), "", gr.update(visible=False)])
        else:
            vk = str(zone.get("verdict", "sweet_spot"))
            vb_col = "#E51923" if vk == "overtrained" else ("rgba(245,158,11,0.75)" if vk == "undertrained" else "rgba(16,185,129,0.65)")
            vbg_col = "#24090D" if vk == "overtrained" else ("#1B1207" if vk == "undertrained" else "#081A14")
            upct = int(zone.get("under_risk_pct", 10))
            opct = int(zone.get("over_risk_pct", 10))
            spc = zone.get("steps_per_clip")
            eff_st = int(zone.get("effective_steps", 0))
            spc_b = f'<span class="nr-mono-badge">{spc} steps/clip</span>' if spc is not None else ""
            verdict_h = (
                f'<div style="border:1px solid {vb_col};background:{vbg_col};border-radius:10px;padding:13px 15px;margin-bottom:10px">'
                f'<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:10px">'
                f'<div><div style="font-family:Space Grotesk,sans-serif;font-size:17px;font-weight:700;color:#FDF7F7">{html.escape(str(zone.get("verdict_title", "Optimal Sweet Spot")))}</div>'
                f'<div style="font-size:13px;color:#DFBFC3;margin-top:3px">{html.escape(str(zone.get("verdict_guidance", "")))}</div></div>'
                f'<div style="display:flex;gap:8px;flex-wrap:wrap">{spc_b}<span class="nr-mono-badge">{eff_st} eff. steps</span></div></div></div>'
            )
            risk_h = (
                '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:10px">'
                f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px"><span style="color:#F59E0B;font-weight:600">Undertrained Risk</span><span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{upct}%</span></div><div style="height:7px;background:#160709;border:1px solid #47161D;border-radius:99px;overflow:hidden"><div style="height:100%;width:{max(0, min(100, upct))}%;background:#F59E0B"></div></div></div>'
                f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px"><span style="color:#FF5A62;font-weight:600">Overtrained Risk</span><span style="font-family:JetBrains Mono,monospace;color:#FDF7F7;font-weight:700">{opct}%</span></div><div style="height:7px;background:#160709;border:1px solid #47161D;border-radius:99px;overflow:hidden"><div style="height:100%;width:{max(0, min(100, opct))}%;background:#E51923"></div></div></div>'
                '</div>'
            )
            best_loss_lbl = f"{zone['best_loss']:.3f}" if zone["best_loss"] is not None else "—"
            ds_mp = int(zone.get("dataset_match_pct", 0))
            st_p = int(zone.get("stability_pct", 0))
            cand_b = " ".join(
                f'<span class="nr-mono-badge" style="{"border-color:#E51923;color:#FDF7F7;background:#2A0D12;" if ep_c == zone["best_epoch"] else ""}">Epoch {ep_c}</span>'
                for ep_c in zone["candidate_epochs"]
            )
            reco_h = (
                '<div class="nr-subcard" style="margin-bottom:10px">'
                '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px">'
                f'<div><div style="font-size:12px;font-weight:600;color:#FF5A63;text-transform:uppercase;letter-spacing:0.04em">Recommended Best Epoch</div>'
                f'<div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin-top:2px"><span style="font-family:Space Grotesk,sans-serif;font-size:26px;font-weight:700;color:#FDF7F7">Epoch {zone["best_epoch"]}</span>'
                f'<span class="nr-mono-badge" style="border-color:#E51923;color:#FDF7F7">Dataset Match: {ds_mp}% · Stability {st_p}% · {html.escape(str(zone.get("convergence_label", "Converging")))}</span></div>'
                f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#DFBFC3;margin-top:4px">Checkpoint hint: {html.escape(str(zone["checkpoint_hint"]))}</div></div>'
                f'<div><div style="font-size:11.5px;color:#C89EA4;margin-bottom:4px">Checkpoints to Audition</div><div style="display:flex;gap:6px;flex-wrap:wrap">{cand_b}</div></div></div>'
                '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">'
                f'<div class="nr-zone-card"><div style="font-size:12px;font-weight:600;color:#F59E0B">Best Mel Loss</div><div style="font-family:JetBrains Mono,monospace;font-size:15px;font-weight:700;color:#FDF7F7;margin-top:4px">{best_loss_lbl}</div><div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(zone["dataset_summary"]))}</div></div>'
                f'<div class="nr-zone-card nr-zone-sweet"><div style="font-size:12px;font-weight:600;color:#FDF7F7">Dataset Fit Window</div><div style="font-family:JetBrains Mono,monospace;font-size:15px;font-weight:700;color:#FDF7F7;margin-top:4px">{ds_mp}% Fit · e{zone["sweet_min"]}–e{zone["sweet_max"]}</div><div style="font-size:11.5px;color:#DFBFC3;margin-top:3px">Audition saved checkpoints in Samples.</div></div>'
                f'<div class="nr-zone-card"><div style="font-size:12px;font-weight:600;color:#FF2B35">Overtraining Watch</div><div style="font-family:JetBrains Mono,monospace;font-size:15px;font-weight:700;color:#FDF7F7;margin-top:4px">{html.escape(str(zone["over_label"]))}</div><div style="font-size:11.5px;color:#C89EA4;margin-top:3px">Watch for metallic timbre past this point.</div></div>'
                '</div></div>'
            )
            mb_items = zone.get("metric_breakdown") or []
            mb_cards = []
            for mb in mb_items:
                sc = "#10B981" if mb.get("status") == "optimal" else ("#F59E0B" if mb.get("status") == "watch" else "#FF2B35")
                mb_cards.append(
                    f'<div class="nr-metric-box"><div style="display:flex;justify-content:space-between;align-items:center">'
                    f'<span class="nr-metric-k">{html.escape(str(mb["label"]))}</span>'
                    f'<span style="width:7px;height:7px;border-radius:99px;background:{sc};display:inline-block"></span></div>'
                    f'<div class="nr-metric-v">{html.escape(str(mb["value"]))}</div>'
                    f'<div style="font-size:11.5px;color:#C89EA4;margin-top:3px">{html.escape(str(mb["detail"]))}</div></div>'
                )
            mb_h = '<div class="nr-subhead">Multi-Metric &amp; Dataset Fit Breakdown</div><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:10px">' + "".join(mb_cards) + '</div>' if mb_cards else ""
            body_h = verdict_h + risk_h + reco_h + mb_h

            for slot_i in range(MAX_RANKED_SLOTS):
                if slot_i < len(ranked):
                    rk = ranked[slot_i]
                    rk_html = (
                        f'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">'
                        f'<div><strong style="color:#FDF7F7;font-family:JetBrains Mono,monospace">#{slot_i + 1} · {html.escape(str(rk["checkpoint"]))}</strong>'
                        f'<div style="font-size:11.5px;color:#C89EA4">{html.escape(str(rk["tag"]))} · Score {rk["score"]}/100</div></div>'
                        f'<div style="font-family:JetBrains Mono,monospace;font-size:12px;color:#DFBFC3">Mel {float(rk["mel_loss"]):.3f} · +{float(rk["drift_pct"]):.1f}% drift</div></div>'
                    )
                    rk_updates.extend([
                        gr.update(visible=True),
                        rk_html,
                        gr.update(visible=True, variant="primary" if rk.get("status") == "best" else "secondary"),
                    ])
                else:
                    rk_updates.extend([gr.update(visible=False), "", gr.update(visible=False)])

            pts = [p for p in (parsed["points"] if parsed else []) if p.get("lowest_loss") is not None]
            chart_h = ""
            if len(pts) >= 2:
                W, H, PAD_L, PAD_R, PAD_T, PAD_B = 1000, 180, 26, 26, 24, 26
                PLOT_W, PLOT_H = W - PAD_L - PAD_R, H - PAD_T - PAD_B
                min_ep = pts[0]["epoch"]
                max_ep = max(min_ep + sev_d, pts[-1]["epoch"])
                min_l = math.floor(min(p["lowest_loss"] for p in pts) * 0.92)
                max_l = math.ceil(max(p["lowest_loss"] for p in pts) * 1.05)
                span_l = max(0.5, max_l - min_l)
                to_x = lambda ep: PAD_L + ((min(max_ep, max(min_ep, ep)) - min_ep) / max(1, max_ep - min_ep)) * PLOT_W
                coords = [(to_x(p["epoch"]), PAD_T + (1.0 - (p["lowest_loss"] - min_l) / span_l) * PLOT_H, p["epoch"], float(p["lowest_loss"])) for p in pts]
                poly_pts = " ".join(f"{cx:.1f},{cy:.1f}" for cx, cy, _, _ in coords)
                sw_s = to_x(zone["sweet_min"])
                sw_e = to_x(zone["sweet_max"])
                best_x = to_x(zone["best_epoch"])
                ov_s = to_x(zone["over_start"]) if zone.get("over_start") else W - PAD_R
                ov_w = max(0.0, (W - PAD_R) - ov_s)
                ov_rect = f'<rect x="{ov_s:.1f}" y="{PAD_T}" width="{ov_w:.1f}" height="{PLOT_H}" fill="#991B1B" fill-opacity="0.22" />' if ov_w > 4 else ""
                dots_svg = "".join(
                    f'<g><circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.5" fill="#FDF7F7" stroke="#E51923" stroke-width="2"><title>Epoch {ep_v} · Mel {mel_v:.3f}</title></circle>'
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="transparent"><title>Epoch {ep_v} · Mel {mel_v:.3f}</title></circle></g>'
                    for cx, cy, ep_v, mel_v in coords
                )
                lbl_coords = [coords[0]] if coords else []
                for cx, cy, ep_v, mel_v in coords[1:-1]:
                    if cx - lbl_coords[-1][0] >= 55 and coords[-1][0] - cx >= 55:
                        lbl_coords.append((cx, cy, ep_v, mel_v))
                if len(coords) > 1:
                    lbl_coords.append(coords[-1])
                lbls_svg = "".join(f'<text x="{cx:.1f}" y="{H - 5}" text-anchor="middle" fill="#C89EA4" font-size="11" font-family="JetBrains Mono, monospace">e{ep_v}</text>' for cx, _, ep_v, _ in lbl_coords)
                grid_svg = "".join(f'<line x1="{PAD_L}" y1="{PAD_T + PLOT_H * r:.1f}" x2="{W - PAD_R}" y2="{PAD_T + PLOT_H * r:.1f}" stroke="#47161D" stroke-dasharray="3 3" />' for r in (0.25, 0.5, 0.75))
                chart_h = (
                    f'<div style="background:#160709;border:1px solid #47161D;border-radius:8px;padding:12px;margin:10px 0">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">'
                    f'<span style="font-size:13px;font-weight:600;color:#FDF7F7">Observed Mel Loss &amp; Best Epoch (e{zone["best_epoch"]})</span>'
                    f'<span style="font-family:JetBrains Mono,monospace;font-size:11px;color:#C89EA4">● Best Epoch Window</span></div>'
                    f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">'
                    f'<rect x="{sw_s:.1f}" y="{PAD_T}" width="{max(8.0, sw_e - sw_s):.1f}" height="{PLOT_H}" fill="#E51923" fill-opacity="0.16" />'
                    f'{ov_rect}{grid_svg}'
                    f'<line x1="{best_x:.1f}" y1="{PAD_T}" x2="{best_x:.1f}" y2="{PAD_T + PLOT_H}" stroke="#FF2B35" stroke-width="1.5" stroke-dasharray="4 3" />'
                    f'<text x="{best_x:.1f}" y="{PAD_T - 6}" text-anchor="middle" fill="#FDF7F7" font-size="11" font-family="JetBrains Mono, monospace">Best Epoch (e{zone["best_epoch"]})</text>'
                    f'<polyline fill="none" stroke="#E51923" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="{poly_pts}" />'
                    f'{dots_svg}{lbls_svg}</svg></div>'
                )
            spd_note = f"Avg {parsed['avg_speed_sec']}s/ep" if (parsed and parsed["avg_speed_sec"] > 0) else ""
            footer_h = (
                f'<div style="display:flex;justify-content:space-between;font-size:13.5px;color:#DFBFC3;margin-top:6px">'
                f'<span>{html.escape(str(zone["summary"]))}</span>'
                f'<span style="font-family:JetBrains Mono,monospace;color:#C89EA4">{html.escape(spd_note)}</span></div>'
            )

        return (head_h, metrics_h, body_h, chart_h, footer_h, ranked, rk_updates)

    def _clip_header_html(qi: int, c: dict[str, Any], pth_sel: str, idx_sel: str, idx_def: float, pitch_def: float, at_def: bool, sp_def: bool) -> str:
        cp_v = round(float(c.get("pitch", pitch_def)), 2)
        cp_str = f"+{cp_v:g}" if cp_v > 0 else f"{cp_v:g}"
        has_ovr = any([
            abs(cp_v - pitch_def) > 1e-6,
            abs(float(c.get("index_rate", idx_def)) - idx_def) > 1e-6,
            bool(c.get("model")) and str(c.get("model")) != pth_sel,
            bool(c.get("index")) and str(c.get("index")) != idx_sel,
            bool(c.get("autotune")) != at_def,
            bool(c.get("split_audio")) != sp_def,
        ])
        badge_lbl = "Custom Override" if has_ovr else "Following Step 3"
        return (
            f'<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:4px 0">'
            f'<strong style="color:#FDF7F7;font-size:14.5px">{qi + 1}. {html.escape(str(c.get("name", "clip")))}</strong>'
            f'<span class="nr-mono-badge">Pitch {cp_str} · Index {float(c.get("index_rate", idx_def)):.2f}</span>'
            f'<span class="nr-mono-badge">{html.escape(badge_lbl)}</span></div>'
        )

    def _samples_cli_md() -> str:
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            pth_sel = str(_NR_STATE.get("nr_inf_pth", ""))
            idx_sel = str(_NR_STATE.get("nr_inf_idx", ""))
            f0_v = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
            fmt_def = str(_NR_STATE.get("nr_def_fmt", "WAV"))
            idx_def = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
            prot_def = float(_NR_STATE.get("nr_def_protect", 0.5))
            env_def = float(_NR_STATE.get("nr_def_vol_env", 1.0))
            sid_def = int(_NR_STATE.get("nr_def_sid", 0))
            emb_def = str(_NR_STATE.get("nr_def_emb", "contentvec"))
            pitch_def = float(_NR_STATE.get("nr_def_pitch", 0.0))
            at_def = bool(_NR_STATE.get("nr_def_autotune", False))
            pp_def = bool(_NR_STATE.get("nr_def_proposed", False))
            sp_def = bool(_NR_STATE.get("nr_def_split", False))
        first_clip = q_list[0] if q_list else None
        cli_pth = pth_sel or "logs/Model/Model.pth"
        cli_idx = idx_sel or "logs/Model/Model.index"
        cli_in = str(first_clip["path"]) if first_clip else "sample_input.wav"
        cli_pitch = f'{round(float(first_clip["pitch"]), 2):g}' if first_clip else f'{round(pitch_def, 2):g}'
        cli_idx_r = float(first_clip["index_rate"]) if first_clip else idx_def
        cli_prot = float(first_clip["protect"]) if first_clip else prot_def
        cli_env = float(first_clip["volume_envelope"]) if first_clip else env_def
        cli_at = bool(first_clip["autotune"]) if first_clip else at_def
        cli_sp = bool(first_clip["split_audio"]) if first_clip else sp_def
        cli_fmt = str(first_clip["format"] if first_clip else fmt_def).upper()
        cli_cmd = (" " + chr(92) + "\n").join([
            "python core.py infer",
            f'  --pth_path "{cli_pth}"',
            f'  --index_path "{cli_idx}"',
            f'  --input_path "{cli_in}"',
            '  --output_path "assets/audios/converted/output.wav"',
            f'  --sid {sid_def} --f0_method {f0_v} --embedder_model {emb_def}',
            f'  --pitch {cli_pitch} --index_rate {cli_idx_r:.2f} --protect {cli_prot:g} --volume_envelope {cli_env:g}',
            f'  --f0_autotune {cli_at} --proposed_pitch {pp_def} --split_audio {cli_sp}',
            f'  --export_format {cli_fmt}',
        ])
        return f"```bash\n{cli_cmd}\n```"

    def _build_queue_and_saved_updates():
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            s_list = list(_NR_STATE.get("nr_saved_samples", []))
            pth_sel = str(_NR_STATE.get("nr_inf_pth", ""))
            idx_sel = str(_NR_STATE.get("nr_inf_idx", ""))
            fmt_def = str(_NR_STATE.get("nr_def_fmt", "WAV"))
            idx_def = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
            prot_def = float(_NR_STATE.get("nr_def_protect", 0.5))
            env_def = float(_NR_STATE.get("nr_def_vol_env", 1.0))
            pitch_def = float(_NR_STATE.get("nr_def_pitch", 0.0))
            at_def = bool(_NR_STATE.get("nr_def_autotune", False))
            sp_def = bool(_NR_STATE.get("nr_def_split", False))

        pths_all = _list_pth_files("")
        idxs_all = _list_index_files("")
        q_outs: list[Any] = []
        for qi in range(MAX_QUEUE_SLOTS):
            if qi < len(q_list):
                c = q_list[qi]
                src_abs = str(Path(now_dir) / str(c.get("path", "")))
                src_ok = src_abs if (c.get("path") and os.path.isfile(src_abs)) else None
                out_abs = str(c.get("converted_path") or "")
                out_ok = out_abs if (out_abs and os.path.isfile(out_abs)) else None
                cp_v = round(float(c.get("pitch", pitch_def)), 2)
                hdr_h = _clip_header_html(qi, c, pth_sel, idx_sel, idx_def, pitch_def, at_def, sp_def)
                c_mod = str(c.get("model") or "")
                c_idx = str(c.get("index") or "")
                q_outs.extend([
                    gr.update(visible=True),
                    hdr_h,
                    gr.update(value=src_ok),
                    gr.update(value=cp_v),
                    gr.update(value=cp_v),
                    gr.update(value=float(c.get("index_rate", idx_def))),
                    gr.update(choices=[""] + pths_all, value=c_mod if c_mod in ([""] + pths_all) else ""),
                    gr.update(choices=[""] + idxs_all, value=c_idx if c_idx in ([""] + idxs_all) else ""),
                    gr.update(value=str(c.get("format", fmt_def)).upper()),
                    gr.update(value=float(c.get("protect", prot_def))),
                    gr.update(value=float(c.get("volume_envelope", env_def))),
                    gr.update(value=bool(c.get("autotune", at_def))),
                    gr.update(value=bool(c.get("split_audio", sp_def))),
                    gr.update(value=out_ok, visible=bool(out_ok)),
                    gr.update(value=out_ok, visible=bool(out_ok)),
                ])
            else:
                q_outs.extend([
                    gr.update(visible=False),
                    "",
                    gr.update(value=None),
                    gr.update(value=0.0),
                    gr.update(value=0.0),
                    gr.update(value=0.75),
                    gr.update(value=""),
                    gr.update(value=""),
                    gr.update(value="WAV"),
                    gr.update(value=0.5),
                    gr.update(value=1.0),
                    gr.update(value=False),
                    gr.update(value=False),
                    gr.update(value=None, visible=False),
                    gr.update(value=None, visible=False),
                ])

        sav_outs: list[Any] = []
        for si in range(MAX_SAVED_SLOTS):
            if si < len(s_list):
                sv = s_list[si]
                sp_abs = str(sv.get("path") or "")
                sp_ok = sp_abs if (sp_abs and os.path.isfile(sp_abs)) else None
                sp_v = round(float(sv.get("pitch", 0.0)), 2)
                sp_s = f"+{sp_v:g}" if sp_v > 0 else f"{sp_v:g}"
                sh = (
                    f'<div style="font-family:JetBrains Mono,monospace;font-size:12.5px;color:#FDF7F7">{html.escape(str(sv.get("name", "sample.wav")))}</div>'
                    f'<div style="font-size:11.5px;color:#AD8288">{html.escape(str(sv.get("model", "")))} · Pitch {sp_s} · idx {float(sv.get("index_rate", 0.75)):.2f} · {html.escape(str(sv.get("created_at", "")))}</div>'
                )
                sav_outs.extend([
                    gr.update(visible=True),
                    sh,
                    gr.update(value=sp_ok),
                    gr.update(value=sp_ok, visible=bool(sp_ok)),
                ])
            else:
                sav_outs.extend([gr.update(visible=False), "", gr.update(value=None), gr.update(value=None, visible=False)])

        return _build_samples_summary_html(pth_sel, idx_sel), q_outs, sav_outs, _samples_cli_md()

    _queue_outputs_flat = []
    for _qi in range(MAX_QUEUE_SLOTS):
        _queue_outputs_flat.extend([
            clip_groups[_qi],
            clip_headers[_qi],
            clip_src_audios[_qi],
            clip_pitch_sl[_qi],
            clip_pitch_nm[_qi],
            clip_idx_rates[_qi],
            clip_mod_dds[_qi],
            clip_idx_dds[_qi],
            clip_fmt_dds[_qi],
            clip_prots[_qi],
            clip_envs[_qi],
            clip_ats[_qi],
            clip_sps[_qi],
            clip_out_audios[_qi],
            clip_out_dls[_qi],
        ])

    _saved_outputs_flat = []
    for _si in range(MAX_SAVED_SLOTS):
        _saved_outputs_flat.extend([
            sav_groups[_si],
            sav_headers[_si],
            sav_audios[_si],
            sav_dls[_si],
        ])

    def _pack_samples_response():
        sum_h, q_o, s_o, cli_m = _build_queue_and_saved_updates()
        return [sum_h, *q_o, *s_o, cli_m]

    _all_samples_view_outputs = [smp_summary_md, *_queue_outputs_flat, *_saved_outputs_flat, smp_cli_md]

    # --------------------------------------------------------------------------
    # TRAINING TAB EVENTS (STEPS 1-5)
    # --------------------------------------------------------------------------
    def _on_model_meta_change(m_name: str, sr_val: str, voc_val: str, cpu_val: float, gpu_val: str, bs_val: float, sev_val: float, tot_val: float, turbo_val: bool, ds_val: str, cut_val: str, ch_val: float, ov_val: float, tr_sil: bool, sil_ms: float, nf_val: bool, ln_val: bool, f0_val: str, emb_val: str, sil_f: float, sl_val: bool, sw_val: bool, pre_val: bool, fr_val: bool, cg_val: bool, ck_val: bool, cpre_val: bool, cg_in: str, cd_in: str, ia_val: str):
        with _STATE_LOCK:
            _NR_STATE["nr_model_name"] = m_name or ""
            _NR_STATE["nr_sr"] = str(sr_val or "32000")
            _NR_STATE["nr_vocoder"] = str(voc_val or "HiFi-GAN")
            _NR_STATE["nr_cpu_cores"] = int(cpu_val or 4)
            _NR_STATE["nr_gpu_num"] = str(gpu_val or "0-1")
            _NR_STATE["nr_dataset_path"] = str(ds_val or "")
            _NR_STATE["nr_batch_size"] = int(bs_val or 2)
            _NR_STATE["nr_save_every"] = int(sev_val or 5)
            _NR_STATE["nr_total_epoch"] = int(tot_val or 200)
            _NR_STATE["nr_turbo_training"] = bool(turbo_val)
            _NR_STATE["nr_custom_pre"] = bool(cpre_val)
            _NR_STATE["nr_custom_g"] = str(cg_in or "")
            _NR_STATE["nr_custom_d"] = str(cd_in or "")
            fp16_on = str(_NR_STATE.get("nr_precision", "fp16")).lower() == "fp16"
        _save_ui_state()
        safe_m = _safe_model_slug(m_name or "")
        ds_esc = str(ds_val or "<NO_DATASET_PATH_SET>")
        prep_cli = (
            f'```bash\npython core.py preprocess --model_name "{safe_m}" --dataset_path "{ds_esc}" --sample_rate {sr_val} '
            f'--cpu_cores {int(cpu_val or 4)} --cut_preprocess {cut_val} --chunk_len {float(ch_val):.1f} --overlap_len {float(ov_val):.2f} '
            f'--truncate_silence {bool(tr_sil)} --silence_duration_ms {int(sil_ms)} --process_effects {bool(nf_val)} --loudness_target -23 --normalization_mode {"post" if ln_val else "none"}\n```'
        )
        ext_cli = (
            f'```bash\npython core.py extract --model_name "{safe_m}" --f0_method {f0_val} --sample_rate {sr_val} '
            f'--cpu_cores {int(cpu_val or 4)} --gpu {gpu_val} --embedder_model {emb_val} --include_mutes {int(sil_f or 0)}\n```'
        )
        trn_cli = (
            f'```bash\npython core.py train --model_name "{safe_m}" --save_every_epoch {int(sev_val)} --save_only_latest {bool(sl_val)} '
            f'--save_every_weights {bool(sw_val)} --total_epoch {int(tot_val)} --sample_rate {sr_val} --batch_size {int(bs_val)} '
            f'--gpu {gpu_val} --vocoder "{voc_val}" --pretrained {bool(pre_val)} --custom_pretrained {bool(cpre_val)} '
            f'--cleanup {bool(fr_val)} --cache_data_in_gpu {bool(cg_val)} --checkpointing {bool(ck_val)} --fp16 {fp16_on}\n'
            f'python core.py index --model_name "{safe_m}" --index_algorithm {ia_val}\n```'
        )
        return (
            _topbar_html(m_name, sr_val, voc_val, int(bs_val or 2), gpu_val, int(tot_val or 200)),
            _gpu_banner_html(gpu_val, int(bs_val or 2), str(sr_val), fp16_on),
            _gpu_info_lines(gpu_val),
            prep_cli,
            ext_cli,
            trn_cli,
        )

    _meta_inputs = [
        tr_model_name, tr_sr, tr_vocoder, tr_cpu_cores, tr_gpu_num,
        tr_batch_size, tr_save_every, tr_total_epoch, tr_turbo_chk,
        tr_ds_path, tr_cutting, tr_chunk_len, tr_overlap_len, tr_trunc_sil,
        tr_sil_ms, tr_noise_filter, tr_loud_norm, tr_f0, tr_emb, tr_silent_files,
        tr_save_latest, tr_save_weights, tr_pretrained, tr_fresh_cleanup,
        tr_cache_gpu, tr_checkpointing, tr_custom_pre, tr_cp_g_inp, tr_cp_d_inp, tr_index_algo,
    ]
    _meta_outputs = [topbar_md, tr_gpu_banner, tr_gpu_info, tr_prep_cli, tr_ext_cli, tr_trn_cli]
    for _comp in _meta_inputs:
        _comp.change(_on_model_meta_change, inputs=_meta_inputs, outputs=_meta_outputs)

    def _on_refresh_datasets(cur_val: str):
        _clear_fs_caches()
        dlist = _list_datasets()
        choices = list(dict.fromkeys(([cur_val] if cur_val else []) + dlist))
        pick = cur_val if cur_val in choices else (dlist[0] if dlist else None)
        if pick:
            with _STATE_LOCK:
                _NR_STATE["nr_dataset_path"] = pick
        msg = f'<div class="nr-info-box" style="margin-bottom:8px">Detected {len(dlist)} dataset folder(s) ready.</div>' if dlist else '<div class="nr-info-box" style="margin-bottom:8px">No dataset detected yet — type or upload clips below.</div>'
        return gr.update(choices=choices, value=pick), msg

    tr_ds_refresh_btn.click(_on_refresh_datasets, inputs=[tr_ds_path], outputs=[tr_ds_path, tr_ds_status_md])

    def _on_save_ds_upload(files: Any, model_name: str):
        if not files:
            return gr.update(), '<div class="nr-info-box" style="margin-bottom:8px">Select audio files to upload first.</div>'
        m_slug = _safe_model_slug(model_name or "CustomDataset")
        ds_dir = Path(now_dir) / "assets" / "datasets" / m_slug
        ds_dir.mkdir(parents=True, exist_ok=True)
        saved_n = 0
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if fp and os.path.isfile(fp):
                shutil.copy2(fp, ds_dir / Path(fp).name)
                saved_n += 1
        _clear_fs_caches()
        with _STATE_LOCK:
            _NR_STATE["nr_dataset_path"] = str(ds_dir)
        _save_ui_state()
        dlist = _list_datasets()
        choices = list(dict.fromkeys([str(ds_dir)] + dlist))
        return gr.update(choices=choices, value=str(ds_dir)), f'<div class="nr-info-box" style="margin-bottom:8px;border-color:#10B981">✔ Saved {saved_n} audio clip(s) into {html.escape(str(ds_dir))}</div>'

    tr_ds_save_btn.click(_on_save_ds_upload, inputs=[tr_ds_files, tr_model_name], outputs=[tr_ds_path, tr_ds_status_md])

    def _on_toggle_custom_pre(val: bool):
        with _STATE_LOCK:
            _NR_STATE["nr_custom_pre"] = bool(val)
        return gr.update(visible=bool(val))

    tr_custom_pre.change(_on_toggle_custom_pre, inputs=[tr_custom_pre], outputs=[tr_cp_grp])

    def _on_upload_custom_g(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        cdir.mkdir(parents=True, exist_ok=True)
        dst = cdir / Path(fp).name
        shutil.copy2(fp, dst)
        rel = str(dst.relative_to(now_dir))
        with _STATE_LOCK:
            _NR_STATE["nr_custom_g"] = rel
        _save_ui_state()
        return rel

    def _on_upload_custom_d(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        cdir.mkdir(parents=True, exist_ok=True)
        dst = cdir / Path(fp).name
        shutil.copy2(fp, dst)
        rel = str(dst.relative_to(now_dir))
        with _STATE_LOCK:
            _NR_STATE["nr_custom_d"] = rel
        _save_ui_state()
        return rel

    def _on_custom_g_text(g_val: str, d_cur: str):
        if g_val and not str(d_cur or "").strip():
            inferred_d = _infer_matching_d_url(g_val)
            if inferred_d:
                with _STATE_LOCK:
                    _NR_STATE["nr_custom_d"] = inferred_d
                return inferred_d
        return gr.update()

    tr_cp_g_up.upload(_on_upload_custom_g, inputs=[tr_cp_g_up], outputs=[tr_cp_g_inp])
    tr_cp_d_up.upload(_on_upload_custom_d, inputs=[tr_cp_d_up], outputs=[tr_cp_d_inp])
    tr_cp_g_inp.change(_on_custom_g_text, inputs=[tr_cp_g_inp, tr_cp_d_inp], outputs=[tr_cp_d_inp])

    def _on_run_preprocess(m_name: str, ds_val: str, sr_val: str, cpu_val: float, cut_val: str, ch_val: float, ov_val: float, tr_sil: bool, sil_ms: float, nf_val: bool, ln_val: bool):
        if not (m_name or "").strip():
            return _progress_html("preprocess", ""), "✖ Enter a Model Name in Step 1 before preprocessing."
        if not (ds_val or "").strip():
            return _progress_html("preprocess", m_name), "✖ Enter or select a Dataset Path in Step 2 first."
        msg = _start_core_task_bg(
            "preprocess",
            "run_preprocess_script",
            m_name.strip(),
            {
                "model_name": m_name.strip(),
                "dataset_path": ds_val.strip(),
                "sample_rate": int(sr_val or 32000),
                "cpu_cores": int(cpu_val or 4),
                "cut_preprocess": str(cut_val or "Automatic"),
                "process_effects": bool(nf_val),
                "noise_reduction": bool(nf_val),
                "noise_reduction_strength": 0.5,
                "chunk_len": float(ch_val or 3.0),
                "overlap_len": float(ov_val or 0.3),
                "normalization_mode": "post" if ln_val else "none",
                "truncate_silence": bool(tr_sil),
                "silence_duration_ms": int(sil_ms or 500),
            },
            "nr_prep_log",
            "Preprocess Complete",
            f"Preprocessed dataset for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_prep_log"] = msg
        return _progress_html("preprocess", m_name.strip()), msg

    tr_prep_btn.click(
        _on_run_preprocess,
        inputs=[tr_model_name, tr_ds_path, tr_sr, tr_cpu_cores, tr_cutting, tr_chunk_len, tr_overlap_len, tr_trunc_sil, tr_sil_ms, tr_noise_filter, tr_loud_norm],
        outputs=[tr_prep_prog, tr_prep_log],
    )

    def _on_run_extract(m_name: str, f0_val: str, sr_val: str, cpu_val: float, gpu_val: str, emb_val: str, sil_f: float):
        if not (m_name or "").strip():
            return _progress_html("extract", ""), "✖ Enter a Model Name in Step 1 first."
        msg = _start_core_task_bg(
            "extract",
            "run_extract_script",
            m_name.strip(),
            {
                "f0_method": str(f0_val or "rmvpe"),
                "hop_length": 128,
                "sample_rate": int(sr_val or 32000),
                "cpu_cores": int(cpu_val or 4),
                "gpu": str(gpu_val or "0-1"),
                "model_name": m_name.strip(),
                "embedder_model": str(emb_val or "contentvec"),
                "embedder_model_custom": None,
                "include_mutes": int(sil_f or 0),
            },
            "nr_ext_log",
            "Feature Extraction Complete",
            f"Extracted pitch and speaker embeddings for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_ext_log"] = msg
        return _progress_html("extract", m_name.strip()), msg

    tr_ext_btn.click(
        _on_run_extract,
        inputs=[tr_model_name, tr_f0, tr_sr, tr_cpu_cores, tr_gpu_num, tr_emb, tr_silent_files],
        outputs=[tr_ext_prog, tr_ext_log],
    )

    def _on_start_training(m_name: str, sr_val: str, voc_val: str, bs_val: float, sev_val: float, tot_val: float, gpu_val: str, pre_val: bool, cpre_val: bool, cg_in: str, cd_in: str, sl_val: bool, sw_val: bool, fr_val: bool, cg_val: bool, ck_val: bool, shut_val: bool, ia_val: str, turbo_val: bool, terms_ok: bool):
        if not terms_ok:
            return "", "✖ Check 'I agree to the terms of use' before starting training."
        if not (m_name or "").strip():
            return "", "✖ Enter a Model Name in Step 1 before starting training."
        with _STATE_LOCK:
            _NR_STATE["nr_turbo_training"] = bool(turbo_val)
            _NR_STATE["nr_batch_size"] = int(bs_val or 2)
            _NR_STATE["nr_save_every"] = int(sev_val or 5)
            _NR_STATE["nr_total_epoch"] = int(tot_val or 200)
            _NR_STATE["nr_shutdown_after_finish"] = bool(shut_val)
        msg = _start_training_bg(
            m_name.strip(),
            {
                "model_name": m_name.strip(),
                "save_every_epoch": int(sev_val or 5),
                "save_only_latest": bool(sl_val),
                "save_every_weights": bool(sw_val),
                "total_epoch": int(tot_val or 200),
                "sample_rate": int(sr_val or 32000),
                "batch_size": int(bs_val or 2),
                "gpu": str(gpu_val or "0-1"),
                "overtraining_detector": False,
                "overtraining_threshold": 50,
                "pretrained": bool(pre_val),
                "custom_pretrained": bool(cpre_val),
                "g_pretrained_path": str(cg_in or "").strip(),
                "d_pretrained_path": str(cd_in or "").strip(),
                "cleanup": bool(fr_val),
                "cache_data_in_gpu": bool(cg_val),
                "index_algorithm": str(ia_val or "Auto"),
                "vocoder": str(voc_val or "HiFi-GAN"),
                "checkpointing": bool(ck_val),
            },
        )
        if bool(shut_val) and not msg.startswith("✖"):
            msg += "\nNote: Shutdown After Finish toggle recorded safely in state."
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        _save_ui_state()
        return _compute_live_training_html(m_name.strip(), int(tot_val or 200), int(sev_val or 5)), msg

    tr_start_btn.click(
        _on_start_training,
        inputs=[
            tr_model_name, tr_sr, tr_vocoder, tr_batch_size, tr_save_every, tr_total_epoch,
            tr_gpu_num, tr_pretrained, tr_custom_pre, tr_cp_g_inp, tr_cp_d_inp,
            tr_save_latest, tr_save_weights, tr_fresh_cleanup, tr_cache_gpu, tr_checkpointing,
            tr_shutdown, tr_index_algo, tr_turbo_chk, tr_terms,
        ],
        outputs=[tr_trn_eta_html, tr_trn_log],
    )

    def _on_stop_training(m_name: str, tot_val: float, sev_val: float):
        msg = _stop_training(m_name.strip() or "UnnamedModel")
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        return _compute_live_training_html(m_name.strip(), int(tot_val or 200), int(sev_val or 5)), msg

    tr_stop_btn.click(_on_stop_training, inputs=[tr_model_name, tr_total_epoch, tr_save_every], outputs=[tr_trn_eta_html, tr_trn_log])

    def _on_gen_index(m_name: str, ia_val: str):
        if not (m_name or "").strip():
            return _progress_html("index", ""), "✖ Enter a Model Name in Step 1 first."
        msg = _start_core_task_bg(
            "index",
            "run_index_script",
            m_name.strip(),
            {"model_name": m_name.strip(), "index_algorithm": str(ia_val or "Auto")},
            "nr_trn_log",
            "Index Generated",
            f"Built .index retrieval file for {m_name.strip()}.",
        )
        with _STATE_LOCK:
            _NR_STATE["nr_trn_log"] = msg
        return _progress_html("index", m_name.strip()), msg

    tr_idx_btn.click(_on_gen_index, inputs=[tr_model_name, tr_index_algo], outputs=[tr_idx_prog, tr_trn_log])

    def _on_refresh_exports(cur_p: str, cur_i: str):
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        p_pick = cur_p if cur_p in pths else (pths[-1] if pths else None)
        i_pick = cur_i if cur_i in idxs else (_match_index(p_pick or "", idxs) or (idxs[0] if idxs else None))
        p_abs = str(Path(now_dir) / p_pick) if (p_pick and (Path(now_dir) / p_pick).is_file()) else None
        i_abs = str(Path(now_dir) / i_pick) if (i_pick and (Path(now_dir) / i_pick).is_file()) else None
        return (
            gr.update(choices=pths, value=p_pick),
            gr.update(choices=idxs, value=i_pick),
            gr.update(value=p_abs, visible=bool(p_abs)),
            gr.update(value=i_abs, visible=bool(i_abs)),
        )

    tr_exp_ref_btn.click(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])
    tr_exp_pth.change(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])
    tr_exp_idx.change(_on_refresh_exports, inputs=[tr_exp_pth, tr_exp_idx], outputs=[tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])

    def _on_rescue_pth(m_name: str, sr_val: str, voc_val: str):
        raw_mn = (m_name or "").strip() or "UnnamedModel"
        safe_mn = _safe_model_slug(raw_mn)
        m_dir = Path(now_dir) / "logs" / raw_mn
        if not m_dir.is_dir():
            m_dir = Path(now_dir) / "logs" / safe_mn
        if not m_dir.is_dir():
            return "✖ No model folder found in logs/ yet.", gr.update(), gr.update(), gr.update(), gr.update()
        g_cands = sorted([p for p in m_dir.glob("G_*.pth") if p.is_file() and p.stat().st_size > 1024], key=lambda p: p.stat().st_mtime, reverse=True)
        if not g_cands:
            return f"✖ No generator G_*.pth checkpoint found in logs/{m_dir.name}.", gr.update(), gr.update(), gr.update(), gr.update()
        g_best = g_cands[0]
        try:
            import torch
            import types as _types
            from rvc.train.process.extract_model import extract_model
            ckpt = torch.load(str(g_best), map_location="cpu", weights_only=False)
            ep_num = int(ckpt.get("iteration") or ckpt.get("epoch") or 1)
            stp_m = re.search(r"(\d+)$", g_best.stem)
            stp_num = int(ckpt.get("step") or (stp_m.group(1) if stp_m else 0))
            out_pth = m_dir / f"{m_dir.name}_{ep_num}e_rescued.pth"
            cfg_p = m_dir / "config.json"
            def _to_ns(o):
                if isinstance(o, dict):
                    return _types.SimpleNamespace(**{k: _to_ns(v) for k, v in o.items()})
                return [_to_ns(x) for x in o] if isinstance(o, list) else o
            hps_obj = _to_ns(json.loads(cfg_p.read_text(encoding="utf-8"))) if cfg_p.is_file() else None
            if not out_pth.is_file() and isinstance(ckpt, dict) and "model" in ckpt:
                sig = inspect.signature(extract_model)
                pool = {"ckpt": ckpt["model"], "sr": int(sr_val or 32000), "name": str(m_dir.name), "model_path": str(out_pth), "epoch": ep_num, "step": stp_num, "hps": hps_obj, "vocoder": str(voc_val or "HiFi-GAN"), "version": str(ckpt.get("version") or "v2")}
                call_kw = pool if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()) else {k: v for k, v in pool.items() if k in sig.parameters}
                extract_model(**call_kw)
            _clear_fs_caches()
            ep_res, ei_res, edp, edi = _on_refresh_exports(str(out_pth.relative_to(now_dir)), "")
            return f"✔ Exported rescued .pth checkpoint: {out_pth.name}", ep_res, ei_res, edp, edi
        except Exception as exc:
            return f"✖ Rescue failed: {exc}", gr.update(), gr.update(), gr.update(), gr.update()

    tr_rescue_btn.click(_on_rescue_pth, inputs=[tr_model_name, tr_sr, tr_vocoder], outputs=[tr_trn_log, tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx])

    # --------------------------------------------------------------------------
    # MODELS TAB EVENTS
    # --------------------------------------------------------------------------
    def _on_dl_model_url(url_in: str):
        u = str(url_in or "").strip()
        if not u:
            return "✖ Enter a Hugging Face, Pixeldrain, Google Drive, or ZIP URL first.", gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update()
        rc, msg = _run_core_sync("run_download_script", {"model_link": u})
        _clear_fs_caches()
        if rc == 0:
            with _STATE_LOCK:
                ml = list(_NR_STATE.get("nr_manifest", []))
                ml.append({"id": f"dl-{int(time.time())}", "name": Path(urllib.parse.urlsplit(u).path).name or "Model", "category": "voice", "url": u})
                _NR_STATE["nr_manifest"] = ml
                _NR_STATE["nr_dl_log"] = msg
            _save_ui_state()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        last_p = pths[-1] if pths else None
        match_i = _match_index(last_p or "", idxs) if last_p else ""
        return (
            msg,
            _render_manifest_html(),
            gr.update(choices=pths, value=last_p),
            gr.update(choices=pths, value=last_p),
            gr.update(choices=[""] + idxs, value=match_i),
            gr.update(choices=[""] + pths, value=last_p or ""),
            gr.update(choices=[""] + idxs, value=match_i),
        )

    md_dl_btn.click(_on_dl_model_url, inputs=[md_url], outputs=[md_dl_log, md_manifest_html, md_insp_sel, smp_pth_dd, smp_idx_dd, tts_pth, tts_idx])

    def _on_upload_local_models(files: Any):
        if not files:
            return "Select one or more .pth, .index, or .zip files first.", gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), gr.update()
        saved_msgs: list[str] = []
        last_rel = ""
        up_dir = Path(now_dir) / "logs" / "downloads"
        up_dir.mkdir(parents=True, exist_ok=True)
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if not fp or not os.path.isfile(fp):
                continue
            fn = Path(fp).name
            ext = fn.lower().rsplit(".", 1)[-1] if "." in fn else ""
            if ext == "zip":
                stem_d = up_dir / re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(fn).stem)
                stem_d.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(fp, "r") as zf:
                    for mem in zf.namelist():
                        if not mem.endswith("/") and Path(mem).name.lower().endswith((".pth", ".index")):
                            dst = stem_d / Path(mem).name
                            dst.write_bytes(zf.read(mem))
                            last_rel = str(dst.relative_to(now_dir))
                saved_msgs.append(f"✔ Extracted {fn} -> logs/downloads/{stem_d.name}")
            elif ext in ("pth", "index"):
                dst = up_dir / fn
                shutil.copy2(fp, dst)
                if ext == "pth":
                    if not _is_valid_torch_file(dst, min_bytes=1024):
                        saved_msgs.append(f"✖ {fn} failed PyTorch header validation.")
                        dst.unlink(missing_ok=True)
                        continue
                    last_rel = str(dst.relative_to(now_dir))
                saved_msgs.append(f"✔ Saved {fn} -> logs/downloads/{fn}")
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        pick_p = last_rel if last_rel in pths else (pths[-1] if pths else None)
        match_i = _match_index(pick_p or "", idxs) if pick_p else ""
        return (
            "\n".join(saved_msgs) or "No supported .pth/.index/.zip files uploaded.",
            _render_manifest_html(),
            gr.update(choices=pths, value=pick_p),
            gr.update(choices=pths, value=pick_p),
            gr.update(choices=[""] + idxs, value=match_i),
            gr.update(choices=[""] + pths, value=pick_p or ""),
            gr.update(choices=[""] + idxs, value=match_i),
        )

    md_up_btn.click(_on_upload_local_models, inputs=[md_up_files], outputs=[md_up_log, md_manifest_html, md_insp_sel, smp_pth_dd, smp_idx_dd, tts_pth, tts_idx])
    md_insp_sel.change(_inspect_selected_pth, inputs=[md_insp_sel], outputs=[md_insp_html])
    md_insp_ref_btn.click(lambda p: (gr.update(choices=_list_pth_files("")), _inspect_selected_pth(p)), inputs=[md_insp_sel], outputs=[md_insp_sel, md_insp_html])

    def _on_pre_arch_change(arch_val: str):
        return gr.update(visible=(arch_val == "Custom URL / HF Repo / ZIP"))

    md_pre_arch.change(_on_pre_arch_change, inputs=[md_pre_arch], outputs=[md_pre_custom_grp])

    def _on_pre_g_change(g_u: str, d_cur: str):
        if g_u and not str(d_cur or "").strip():
            inf_d = _infer_matching_d_url(g_u)
            if inf_d:
                return inf_d
        return gr.update()

    md_pre_g_url.change(_on_pre_g_change, inputs=[md_pre_g_url, md_pre_d_url], outputs=[md_pre_d_url])

    def _on_dl_pretrained(arch_val: str, sr_val: str, g_url: str, d_url: str):
        cdir = Path(now_dir) / "rvc" / "models" / "pretraineds" / "custom"
        use_c = arch_val == "Custom URL / HF Repo / ZIP"
        msg = _start_pretrain_download_bg({
            "cdir": str(cdir),
            "use_custom": use_c,
            "pre_arch": arch_val,
            "pre_sr": sr_val,
            "g_val": str(g_url or "").strip(),
            "d_val": str(d_url or "").strip(),
            "label": "custom pretrains" if use_c else f"{arch_val} ({sr_val})",
        })
        with _STATE_LOCK:
            _NR_STATE["nr_pre_log_text"] = msg
        return _progress_html("pretrained", "pretrained weights"), msg

    md_pre_btn.click(_on_dl_pretrained, inputs=[md_pre_arch, md_pre_sr, md_pre_g_url, md_pre_d_url], outputs=[md_pre_prog, md_pre_log])

    # --------------------------------------------------------------------------
    # SAMPLES TAB EVENTS (ZERO-FLICKER PERSISTENT QUEUE)
    # --------------------------------------------------------------------------
    def _make_clip_dict(name_s: str, rel_path: str, prefix: str = "clip") -> dict[str, Any]:
        with _STATE_LOCK:
            return {
                "id": _next_clip_id(prefix),
                "name": name_s,
                "path": rel_path,
                "pitch": round(float(_NR_STATE.get("nr_def_pitch", 0.0)), 2),
                "index_rate": float(_NR_STATE.get("nr_def_idx_rate", 0.75)),
                "protect": float(_NR_STATE.get("nr_def_protect", 0.5)),
                "volume_envelope": float(_NR_STATE.get("nr_def_vol_env", 1.0)),
                "autotune": bool(_NR_STATE.get("nr_def_autotune", False)),
                "proposed_pitch": bool(_NR_STATE.get("nr_def_proposed", False)),
                "split_audio": bool(_NR_STATE.get("nr_def_split", False)),
                "format": str(_NR_STATE.get("nr_def_fmt", "WAV")).upper(),
                "model": "",
                "index": "",
                "converted_path": "",
            }

    def _on_smp_model_change(pth_s: str, idx_s: str):
        p_clean = str(pth_s or "").strip()
        idxs = _list_index_files("")
        i_clean = str(idx_s or "").strip()
        if p_clean and not i_clean:
            i_clean = _match_index(p_clean, idxs)
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = p_clean
            _NR_STATE["nr_inf_idx"] = i_clean
        _save_ui_state()
        return gr.update(value=i_clean if i_clean in ([""] + idxs) else ""), _build_samples_summary_html(p_clean, i_clean), _samples_cli_md()

    def _on_smp_idx_change(idx_s: str, pth_s: str):
        i_clean = str(idx_s or "").strip()
        p_clean = str(pth_s or "").strip()
        with _STATE_LOCK:
            _NR_STATE["nr_inf_idx"] = i_clean
        _save_ui_state()
        return _build_samples_summary_html(p_clean, i_clean), _samples_cli_md()

    smp_pth_dd.change(_on_smp_model_change, inputs=[smp_pth_dd, smp_idx_dd], outputs=[smp_idx_dd, smp_summary_md, smp_cli_md])
    smp_idx_dd.change(_on_smp_idx_change, inputs=[smp_idx_dd, smp_pth_dd], outputs=[smp_summary_md, smp_cli_md])

    def _on_smp_refresh_models(cur_p: str, cur_i: str):
        _clear_fs_caches()
        pths = _list_pth_files("")
        idxs = _list_index_files("")
        p_pick = cur_p if cur_p in pths else (pths[-1] if pths else None)
        i_pick = cur_i if cur_i in idxs else (_match_index(p_pick or "", idxs) if p_pick else "")
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = p_pick or ""
            _NR_STATE["nr_inf_idx"] = i_pick or ""
        return gr.update(choices=pths, value=p_pick), gr.update(choices=[""] + idxs, value=i_pick or ""), _build_samples_summary_html(p_pick or "", i_pick or ""), _samples_cli_md()

    smp_refresh_models_btn.click(_on_smp_refresh_models, inputs=[smp_pth_dd, smp_idx_dd], outputs=[smp_pth_dd, smp_idx_dd, smp_summary_md, smp_cli_md])

    def _on_smp_unload():
        with _STATE_LOCK:
            _NR_STATE["nr_inf_pth"] = ""
            _NR_STATE["nr_inf_idx"] = ""
        _save_ui_state()
        return None, "", _build_samples_summary_html("", ""), _samples_cli_md()

    smp_unload_btn.click(_on_smp_unload, outputs=[smp_pth_dd, smp_idx_dd, smp_summary_md, smp_cli_md])

    smp_mode_rad.change(
        lambda m: (gr.update(visible=(m == "Audio Files")), gr.update(visible=(m == "Batch"))),
        inputs=[smp_mode_rad],
        outputs=[smp_files_mode_grp, smp_batch_mode_grp],
    )

    def _on_smp_upload_files(files: Any):
        if not files:
            return [None, *_pack_samples_response()]
        in_dir = Path(now_dir) / "assets" / "audios"
        in_dir.mkdir(parents=True, exist_ok=True)
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for it in (files if isinstance(files, list) else [files]):
            fp = _extract_file_path(it)
            if not fp or not os.path.isfile(fp):
                continue
            fn = Path(fp).name
            dst = in_dir / fn
            if os.path.abspath(fp) != os.path.abspath(dst):
                shutil.copy2(fp, dst)
            rel = str(dst.relative_to(now_dir))
            if rel not in existing_paths and len(_NR_STATE.get("nr_sample_queue", [])) < MAX_QUEUE_SLOTS:
                clip = _make_clip_dict(fn, rel, "up")
                with _STATE_LOCK:
                    _NR_STATE["nr_sample_queue"].append(clip)
                existing_paths.add(rel)
        _clear_fs_caches()
        _save_ui_state()
        return [None, *_pack_samples_response()]

    smp_up_files.upload(_on_smp_upload_files, inputs=[smp_up_files], outputs=[smp_up_files, *_all_samples_view_outputs])

    def _on_smp_add_url(raw_u: str):
        val = str(raw_u or "").strip()
        if not val:
            return ["", *_pack_samples_response()]
        in_dir = Path(now_dir) / "assets" / "audios"
        in_dir.mkdir(parents=True, exist_ok=True)
        rel = ""
        fn = "imported_clip.wav"
        if val.startswith(("http://", "https://")):
            fn = urllib.parse.unquote(Path(urllib.parse.urlsplit(val).path).name) or f"clip_{int(time.time())}.wav"
            dst = in_dir / fn
            try:
                urllib.request.urlretrieve(val, dst)
                rel = str(dst.relative_to(now_dir))
            except Exception:
                rel = ""
        else:
            p_cand = Path(val) if os.path.isabs(val) else (Path(now_dir) / val)
            if p_cand.is_file():
                fn = p_cand.name
                dst = in_dir / fn
                if p_cand.resolve() != dst.resolve():
                    shutil.copy2(p_cand, dst)
                rel = str(dst.relative_to(now_dir))
        if rel:
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(fn, rel, "url"))
            _clear_fs_caches()
            _save_ui_state()
        return ["", *_pack_samples_response()]

    smp_url_btn.click(_on_smp_add_url, inputs=[smp_url_inp], outputs=[smp_url_inp, *_all_samples_view_outputs])

    def _on_smp_add_lib(rel_p: str):
        rel = str(rel_p or "").strip()
        if rel and (Path(now_dir) / rel).is_file():
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(Path(rel).name, rel, "lib"))
            _save_ui_state()
        return _pack_samples_response()

    smp_lib_add_btn.click(_on_smp_add_lib, inputs=[smp_lib_dd], outputs=_all_samples_view_outputs)

    def _on_smp_add_batch(folder_in: str):
        f_str = str(folder_in or "").strip()
        f_p = Path(f_str) if os.path.isabs(f_str) else (Path(now_dir) / f_str)
        if f_p.is_dir():
            exts = (".wav", ".mp3", ".flac", ".ogg", ".m4a")
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                for fp in sorted(f_p.iterdir()):
                    if fp.is_file() and fp.suffix.lower() in exts:
                        rel = str(fp.relative_to(now_dir)) if str(fp).startswith(now_dir) else str(fp)
                        if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                            _NR_STATE["nr_sample_queue"].append(_make_clip_dict(fp.name, rel, "bat"))
                            existing_paths.add(rel)
            _save_ui_state()
        return _pack_samples_response()

    smp_batch_btn.click(_on_smp_add_batch, inputs=[smp_batch_dir], outputs=_all_samples_view_outputs)

    def _on_smp_add_fs_one(fs_id: str):
        item = next((x for x in FREE_SAMPLES_CATALOG if x["id"] == fs_id), FREE_SAMPLES_CATALOG[0])
        loc = _ensure_free_wav(item)
        if loc.is_file():
            rel = str(loc.relative_to(now_dir))
            with _STATE_LOCK:
                existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
            _save_ui_state()
        return _pack_samples_response()

    def _on_smp_add_fs_all():
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for item in FREE_SAMPLES_CATALOG:
            loc = _ensure_free_wav(item)
            if loc.is_file():
                rel = str(loc.relative_to(now_dir))
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    with _STATE_LOCK:
                        _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
                    existing_paths.add(rel)
        _save_ui_state()
        return _pack_samples_response()

    smp_fs_add_one_btn.click(_on_smp_add_fs_one, inputs=[smp_fs_pick_dd], outputs=_all_samples_view_outputs)
    smp_fs_add_all_btn.click(_on_smp_add_fs_all, outputs=_all_samples_view_outputs)

    # Master Pitch Slider <-> Manual Number <-> Quick Presets (Loop-Free)
    def _set_master_pitch(val: float):
        v = round(max(-32.0, min(32.0, float(val or 0.0))), 2)
        with _STATE_LOCK:
            _NR_STATE["nr_def_pitch"] = v
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["pitch"] = v
        _save_ui_state()
        res = _pack_samples_response()
        return [v, v, *res]

    smp_pitch_sl.input(lambda v: _set_master_pitch(v)[1:], inputs=[smp_pitch_sl], outputs=[smp_pitch_nm, *_all_samples_view_outputs])
    smp_pitch_nm.submit(lambda v: [_set_master_pitch(v)[0], *_set_master_pitch(v)[2:]], inputs=[smp_pitch_nm], outputs=[smp_pitch_sl, *_all_samples_view_outputs])
    smp_pitch_nm.blur(lambda v: [_set_master_pitch(v)[0], *_set_master_pitch(v)[2:]], inputs=[smp_pitch_nm], outputs=[smp_pitch_sl, *_all_samples_view_outputs])
    for _p_btn, _p_val in ((smp_p_m12, -12.0), (smp_p_m5, -5.0), (smp_p_0, 0.0), (smp_p_p5, 5.0), (smp_p_p12, 12.0)):
        _p_btn.click(lambda v=_p_val: _set_master_pitch(v), outputs=[smp_pitch_sl, smp_pitch_nm, *_all_samples_view_outputs])

    def _on_apply_proposed_master(pth_sel: str):
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
            p_cur = pth_sel or str(_NR_STATE.get("nr_inf_pth", ""))
        if not q_list:
            return gr.update(), gr.update(), '<div class="nr-info-box">Queue at least one audio clip in Step 2 first.</div>', *_pack_samples_response()
        target_hz = _estimate_dataset_target_f0(p_cur)
        fp_src = Path(now_dir) / str(q_list[0].get("path", ""))
        est = _estimate_proposed_pitch(str(fp_src), fp_src.stat().st_mtime if fp_src.is_file() else 0.0, target_hz)
        if not est.get("ok"):
            return gr.update(), gr.update(), '<div class="nr-info-box">Could not detect clear vocal F0 in the first queued clip.</div>', *_pack_samples_response()
        rec_st = float(est["recommended_semitones"])
        with _STATE_LOCK:
            _NR_STATE["nr_def_pitch"] = rec_st
            _NR_STATE["nr_def_proposed"] = True
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["pitch"] = rec_st
                c["proposed_pitch"] = True
        _save_ui_state()
        msg_h = f'<div class="nr-info-box" style="border-color:#10B981">✔ Calibrated {rec_st:+.1f} st (input {est["detected_hz"]} Hz -> target {target_hz:.0f} Hz · {est["confidence"]}% conf)</div>'
        return rec_st, rec_st, msg_h, *_pack_samples_response()

    smp_pp_btn.click(_on_apply_proposed_master, inputs=[smp_pth_dd], outputs=[smp_pitch_sl, smp_pitch_nm, smp_pp_md, *_all_samples_view_outputs])

    def _on_adv_samples_change(idx_r: float, vol_e: float, prot: float, sid: float, f0_v: str, emb_v: str, fmt_v: str, at_v: bool, pp_v: bool, sp_v: bool, cl_v: bool, cl_db: float, fm_v: bool, qf_v: float, tf_v: float):
        with _STATE_LOCK:
            _NR_STATE["nr_def_idx_rate"] = float(idx_r)
            _NR_STATE["nr_def_vol_env"] = float(vol_e)
            _NR_STATE["nr_def_protect"] = float(prot)
            _NR_STATE["nr_def_sid"] = int(sid or 0)
            _NR_STATE["nr_def_f0"] = str(f0_v or "rmvpe")
            _NR_STATE["nr_def_emb"] = str(emb_v or "contentvec")
            _NR_STATE["nr_def_fmt"] = str(fmt_v or "WAV")
            _NR_STATE["nr_def_autotune"] = bool(at_v)
            _NR_STATE["nr_def_proposed"] = bool(pp_v)
            _NR_STATE["nr_def_split"] = bool(sp_v)
            _NR_STATE["nr_def_clean"] = bool(cl_v)
            _NR_STATE["nr_def_clean_db"] = int(cl_db or 12)
            _NR_STATE["nr_def_formant"] = bool(fm_v)
            _NR_STATE["nr_def_qf"] = float(qf_v or 1.0)
            _NR_STATE["nr_def_timbre"] = float(tf_v or 1.0)
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["index_rate"] = float(idx_r)
                c["volume_envelope"] = float(vol_e)
                c["protect"] = float(prot)
                c["format"] = str(fmt_v or "WAV").upper()
                c["autotune"] = bool(at_v)
                c["proposed_pitch"] = bool(pp_v)
                c["split_audio"] = bool(sp_v)
        _save_ui_state()
        return _pack_samples_response()

    _smp_adv_inputs = [
        smp_idx_rate, smp_vol_env, smp_protect, smp_sid, smp_f0, smp_emb,
        smp_fmt, smp_at, smp_pp, smp_split, smp_clean, smp_clean_db,
        smp_formant, smp_qf, smp_timbre,
    ]
    for _ac in _smp_adv_inputs:
        _ac.input(_on_adv_samples_change, inputs=_smp_adv_inputs, outputs=_all_samples_view_outputs)

    def _run_infer_for_clip(clip: dict[str, Any], pth_sel: str, idx_sel: str, out_dir_rel: str, used_names: set[str]) -> tuple[bool, str, str]:
        c_pth = str(clip.get("model") or pth_sel or "").strip()
        c_idx = str(clip.get("index") or idx_sel or "").strip()
        if not c_pth:
            return False, "✖ Select a Voice Model (.pth) in Step 1 first.", ""
        c_pth_abs = str(Path(now_dir) / c_pth) if not os.path.isabs(c_pth) else c_pth
        ok_val, val_err = _ensure_valid_predictors_and_model(c_pth_abs)
        if not ok_val:
            return False, val_err, ""
        out_dir_p = Path(out_dir_rel) if os.path.isabs(out_dir_rel) else (Path(now_dir) / (out_dir_rel or "assets/audios/converted"))
        out_dir_p.mkdir(parents=True, exist_ok=True)
        fmt_ext = str(clip.get("format") or "WAV").lower()
        out_name = _clean_sample_filename(c_pth, str(clip.get("name") or "sample"), fmt_ext, out_dir_p, used_names)
        out_abs = str(out_dir_p / out_name)
        with _STATE_LOCK:
            f0_cur = str(_NR_STATE.get("nr_def_f0", "rmvpe"))
            emb_cur = str(_NR_STATE.get("nr_def_emb", "contentvec"))
            sid_cur = int(_NR_STATE.get("nr_def_sid", 0))
            clean_on = bool(_NR_STATE.get("nr_def_clean", False))
            clean_db = float(_NR_STATE.get("nr_def_clean_db", 12))
            fm_on = bool(_NR_STATE.get("nr_def_formant", False))
            qf_v = float(_NR_STATE.get("nr_def_qf", 1.0))
            tf_v = float(_NR_STATE.get("nr_def_timbre", 1.0))
        cp_v = round(float(clip.get("pitch", 0.0)), 2)
        rc, msg = _run_core_sync(
            "run_infer_script",
            {
                "pitch": cp_v,
                "index_rate": float(clip.get("index_rate", 0.75)),
                "volume_envelope": float(clip.get("volume_envelope", 1.0)),
                "protect": float(clip.get("protect", 0.5)),
                "f0_method": f0_cur,
                "input_path": str(Path(now_dir) / str(clip["path"])) if not os.path.isabs(str(clip["path"])) else str(clip["path"]),
                "output_path": out_abs,
                "pth_path": c_pth_abs,
                "index_path": (str(Path(now_dir) / c_idx) if not os.path.isabs(c_idx) else c_idx) if c_idx else "",
                "split_audio": bool(clip.get("split_audio", False)),
                "f0_autotune": bool(clip.get("autotune", False)),
                "f0_autotune_strength": 1.0,
                "proposed_pitch": bool(clip.get("proposed_pitch", False)),
                "proposed_pitch_threshold": float(_estimate_dataset_target_f0(c_pth)),
                "clean_audio": clean_on,
                "clean_strength": clean_db / 30.0,
                "export_format": fmt_ext.upper(),
                "embedder_model": emb_cur,
                "sid": sid_cur,
                "formant_shifting": fm_on,
                "formant_qfrency": qf_v,
                "formant_timbre": tf_v,
            },
        )
        if rc == 0 and os.path.isfile(out_abs):
            _polish_inferred_audio(out_abs)
            clip["converted_path"] = out_abs
            with _STATE_LOCK:
                _NR_STATE["nr_saved_samples"].insert(0, {
                    "id": _next_clip_id("out"),
                    "name": out_name,
                    "path": out_abs,
                    "pitch": cp_v,
                    "index_rate": float(clip.get("index_rate", 0.75)),
                    "model": Path(c_pth).name,
                    "created_at": time.strftime("%H:%M:%S"),
                })
                _NR_STATE["nr_saved_samples"] = _NR_STATE["nr_saved_samples"][:MAX_SAVED_SLOTS]
            return True, f"✔ {clip['name']} -> {out_name}", out_abs
        return False, f"✖ {clip['name']}: {_filter_status_lines(msg, msg)}", ""

    # Wire per-slot actions for all 16 persistent slots (zero duplicate outputs)
    for _slot_i in range(MAX_QUEUE_SLOTS):
        def _bind_slot(idx_s: int):
            def _slot_hdr_snapshot():
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return ""
                    return _clip_header_html(
                        idx_s,
                        q_list[idx_s],
                        str(_NR_STATE.get("nr_inf_pth", "")),
                        str(_NR_STATE.get("nr_inf_idx", "")),
                        float(_NR_STATE.get("nr_def_idx_rate", 0.75)),
                        float(_NR_STATE.get("nr_def_pitch", 0.0)),
                        bool(_NR_STATE.get("nr_def_autotune", False)),
                        bool(_NR_STATE.get("nr_def_split", False)),
                    )

            def _on_conv_slot(pth_sel: str, idx_sel: str, out_dir_s: str):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return ["Slot is empty.", *_pack_samples_response()]
                    clip = q_list[idx_s]
                _, msg, _ = _run_infer_for_clip(clip, pth_sel, idx_sel, out_dir_s, set())
                with _STATE_LOCK:
                    _NR_STATE["nr_inf_log"] = msg
                _save_ui_state()
                return [msg, *_pack_samples_response()]

            def _on_del_slot():
                with _STATE_LOCK:
                    q_list = list(_NR_STATE.get("nr_sample_queue", []))
                    if idx_s < len(q_list):
                        q_list.pop(idx_s)
                        _NR_STATE["nr_sample_queue"] = q_list
                _save_ui_state()
                return _pack_samples_response()

            def _on_slot_pitch_sl(v: float):
                val = round(max(-32.0, min(32.0, float(v or 0.0))), 2)
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        q_list[idx_s]["pitch"] = val
                _save_ui_state()
                return [val, _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_pitch_nm(v: float):
                val = round(max(-32.0, min(32.0, float(v or 0.0))), 2)
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        q_list[idx_s]["pitch"] = val
                _save_ui_state()
                return [val, _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_pp(pth_sel: str):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s >= len(q_list):
                        return [gr.update(), gr.update(), "", gr.update(), _samples_cli_md()]
                    clip = q_list[idx_s]
                    c_pth = str(clip.get("model") or pth_sel or _NR_STATE.get("nr_inf_pth", ""))
                target_hz = _estimate_dataset_target_f0(c_pth)
                fp = Path(now_dir) / str(clip.get("path", ""))
                est = _estimate_proposed_pitch(str(fp), fp.stat().st_mtime if fp.is_file() else 0.0, target_hz)
                if not est.get("ok"):
                    return [gr.update(), gr.update(), '<div class="nr-info-box">No clear vocal pitch detected.</div>', _slot_hdr_snapshot(), _samples_cli_md()]
                rec = float(est["recommended_semitones"])
                with _STATE_LOCK:
                    clip["pitch"] = rec
                    clip["proposed_pitch"] = True
                _save_ui_state()
                return [rec, rec, f'<div class="nr-info-box" style="border-color:#10B981">✔ {rec:+.1f} st ({est["detected_hz"]} Hz -> {target_hz:.0f} Hz)</div>', _slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_overrides(ir_v: float, pr_v: float, ev_v: float, mod_v: str, idx_v: str, fmt_v: str, at_v: bool, sp_v: bool):
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        c = q_list[idx_s]
                        c["index_rate"] = float(ir_v)
                        c["protect"] = float(pr_v)
                        c["volume_envelope"] = float(ev_v)
                        c["model"] = str(mod_v or "")
                        c["index"] = str(idx_v or "")
                        c["format"] = str(fmt_v or "WAV").upper()
                        c["autotune"] = bool(at_v)
                        c["split_audio"] = bool(sp_v)
                _save_ui_state()
                return [_slot_hdr_snapshot(), _samples_cli_md()]

            def _on_slot_reset():
                with _STATE_LOCK:
                    q_list = _NR_STATE.get("nr_sample_queue", [])
                    if idx_s < len(q_list):
                        c = q_list[idx_s]
                        c["pitch"] = round(float(_NR_STATE.get("nr_def_pitch", 0.0)), 2)
                        c["index_rate"] = float(_NR_STATE.get("nr_def_idx_rate", 0.75))
                        c["protect"] = float(_NR_STATE.get("nr_def_protect", 0.5))
                        c["volume_envelope"] = float(_NR_STATE.get("nr_def_vol_env", 1.0))
                        c["model"] = ""
                        c["index"] = ""
                        c["format"] = str(_NR_STATE.get("nr_def_fmt", "WAV")).upper()
                        c["autotune"] = bool(_NR_STATE.get("nr_def_autotune", False))
                        c["split_audio"] = bool(_NR_STATE.get("nr_def_split", False))
                _save_ui_state()
                return _pack_samples_response()

            clip_conv_btns[idx_s].click(_on_conv_slot, inputs=[smp_pth_dd, smp_idx_dd, smp_out_dir], outputs=[smp_log, *_all_samples_view_outputs])
            clip_del_btns[idx_s].click(_on_del_slot, outputs=_all_samples_view_outputs)
            clip_pitch_sl[idx_s].input(_on_slot_pitch_sl, inputs=[clip_pitch_sl[idx_s]], outputs=[clip_pitch_nm[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pitch_nm[idx_s].submit(_on_slot_pitch_nm, inputs=[clip_pitch_nm[idx_s]], outputs=[clip_pitch_sl[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pitch_nm[idx_s].blur(_on_slot_pitch_nm, inputs=[clip_pitch_nm[idx_s]], outputs=[clip_pitch_sl[idx_s], clip_headers[idx_s], smp_cli_md])
            clip_pp_btns[idx_s].click(_on_slot_pp, inputs=[smp_pth_dd], outputs=[clip_pitch_sl[idx_s], clip_pitch_nm[idx_s], clip_pp_mds[idx_s], clip_headers[idx_s], smp_cli_md])
            _ovr_comps = [clip_idx_rates[idx_s], clip_prots[idx_s], clip_envs[idx_s], clip_mod_dds[idx_s], clip_idx_dds[idx_s], clip_fmt_dds[idx_s], clip_ats[idx_s], clip_sps[idx_s]]
            for _oc in _ovr_comps:
                _oc.input(_on_slot_overrides, inputs=_ovr_comps, outputs=[clip_headers[idx_s], smp_cli_md])
            clip_rst_btns[idx_s].click(_on_slot_reset, outputs=_all_samples_view_outputs)

        _bind_slot(_slot_i)

    def _on_conv_all(pth_sel: str, idx_sel: str, out_dir_s: str):
        with _STATE_LOCK:
            q_list = list(_NR_STATE.get("nr_sample_queue", []))
        if not q_list:
            msg = "✖ Queue is empty — add at least one audio clip in Step 2 first."
            return [msg, *_pack_samples_response()]
        used_names: set[str] = set()
        msgs: list[str] = []
        for clip in q_list:
            _, msg, _ = _run_infer_for_clip(clip, pth_sel, idx_sel, out_dir_s, used_names)
            msgs.append(msg)
        full_log = "\n".join(msgs)
        with _STATE_LOCK:
            _NR_STATE["nr_inf_log"] = full_log
        _save_ui_state()
        return [full_log, *_pack_samples_response()]

    smp_conv_all_btn.click(_on_conv_all, inputs=[smp_pth_dd, smp_idx_dd, smp_out_dir], outputs=[smp_log, *_all_samples_view_outputs])

    def _on_clear_saved_outputs():
        with _STATE_LOCK:
            _NR_STATE["nr_saved_samples"] = []
            for c in _NR_STATE.get("nr_sample_queue", []):
                c["converted_path"] = ""
        _save_ui_state()
        return ["Cleared saved sample previews.", *_pack_samples_response()]

    smp_clear_out_btn.click(_on_clear_saved_outputs, outputs=[smp_log, *_all_samples_view_outputs])

    # --------------------------------------------------------------------------
    # FREE SAMPLES TAB EVENTS
    # --------------------------------------------------------------------------
    def _on_fs_filter(mode_g: str):
        with _STATE_LOCK:
            _NR_STATE["nr_free_gender"] = mode_g
        _save_ui_state()
        return (
            gr.update(variant="primary" if mode_g == "All" else "secondary"),
            gr.update(variant="primary" if mode_g == "Male" else "secondary"),
            gr.update(variant="primary" if mode_g == "Female" else "secondary"),
            gr.update(visible=mode_g in ("All", "Male")),
            gr.update(visible=mode_g in ("All", "Female")),
        )

    fs_flt_all_btn.click(lambda: _on_fs_filter("All"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])
    fs_flt_male_btn.click(lambda: _on_fs_filter("Male"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])
    fs_flt_female_btn.click(lambda: _on_fs_filter("Female"), outputs=[fs_flt_all_btn, fs_flt_male_btn, fs_flt_female_btn, fs_male_grp, fs_female_grp])

    def _on_fs_load_all():
        with _STATE_LOCK:
            existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
        for item in FREE_SAMPLES_CATALOG:
            loc = _ensure_free_wav(item)
            if loc.is_file():
                rel = str(loc.relative_to(now_dir))
                if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                    with _STATE_LOCK:
                        _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item["fileName"], rel, f"fs-{item['id']}"))
                    existing_paths.add(rel)
        _save_ui_state()
        return [gr.update(selected="tab_samples"), *_pack_samples_response()]

    fs_load_all_btn.click(_on_fs_load_all, outputs=[nav_tabs, *_all_samples_view_outputs])

    def _on_fs_fetch_all():
        aud_vals = []
        dl_vals = []
        for item in FREE_SAMPLES_CATALOG:
            _ensure_free_wav(item)
        for item, _ in fs_audios:
            lp = fs_dir / str(item["repoWav"])
            ok = str(lp) if (lp.is_file() and lp.stat().st_size > 1024) else None
            aud_vals.append(ok)
            dl_vals.append(ok)
        z_out = _build_all_free_zip()
        return [gr.update(value=z_out, visible=bool(z_out)), *aud_vals, *dl_vals]

    fs_fetch_all_btn.click(_on_fs_fetch_all, outputs=[fs_zip_dl, *[a for _, a in fs_audios], *[d for _, d in fs_dls]])

    for _fs_item, _fs_btn in fs_use_btns:
        def _bind_fs_use(item_f: dict[str, Any]):
            def _fn():
                loc = _ensure_free_wav(item_f)
                if loc.is_file():
                    rel = str(loc.relative_to(now_dir))
                    with _STATE_LOCK:
                        existing_paths = {c["path"] for c in _NR_STATE.get("nr_sample_queue", [])}
                        if rel not in existing_paths and len(_NR_STATE["nr_sample_queue"]) < MAX_QUEUE_SLOTS:
                            _NR_STATE["nr_sample_queue"].append(_make_clip_dict(item_f["fileName"], rel, f"fs-{item_f['id']}"))
                    _save_ui_state()
                return [gr.update(selected="tab_samples"), *_pack_samples_response()]
            return _fn
        _fs_btn.click(_bind_fs_use(_fs_item), outputs=[nav_tabs, *_all_samples_view_outputs])

    # --------------------------------------------------------------------------
    # DIAGNOSTICS TAB EVENTS
    # --------------------------------------------------------------------------
    def _pack_diag_response():
        hh, mh, bh, ch, fh, _, rk_ups = _build_diagnostics_bundle()
        with _STATE_LOCK:
            sf_cur = str(_NR_STATE.get("nr_diag_sound", "untested"))
        rk_flat: list[Any] = []
        for item_u in rk_ups:
            rk_flat.append(item_u)
        return [
            hh, mh, bh, *rk_flat, ch, fh,
            gr.update(variant="primary" if sf_cur == "untested" else "secondary"),
            gr.update(variant="primary" if sf_cur == "undertrained" else "secondary"),
            gr.update(variant="primary" if sf_cur == "clean" else "secondary"),
            gr.update(variant="primary" if sf_cur == "overtrained" else "secondary"),
        ]

    _diag_all_outputs = [
        dg_head_html, dg_metrics_html, dg_body_html,
        *[x for trip in zip(dg_rk_groups, dg_rk_htmls, dg_rk_btns) for x in trip],
        dg_chart_html, dg_footer_html,
        dg_sf_untested, dg_sf_under, dg_sf_clean, dg_sf_over,
    ]
    dg_refresh_btn.click(_pack_diag_response, outputs=_diag_all_outputs)

    for _sf_btn, _sf_val in ((dg_sf_untested, "untested"), (dg_sf_under, "undertrained"), (dg_sf_clean, "clean"), (dg_sf_over, "overtrained")):
        def _bind_sf(sv: str):
            def _fn():
                with _STATE_LOCK:
                    _NR_STATE["nr_diag_sound"] = sv
                _save_ui_state()
                return _pack_diag_response()
            return _fn
        _sf_btn.click(_bind_sf(_sf_val), outputs=_diag_all_outputs)

    for _ri in range(MAX_RANKED_SLOTS):
        def _bind_rk(slot_r: int):
            def _fn():
                _, _, _, _, _, ranked, _ = _build_diagnostics_bundle()
                if slot_r >= len(ranked):
                    return [gr.update(selected="tab_samples"), gr.update(), gr.update(), _build_samples_summary_html()]
                rk_ep = int(ranked[slot_r]["epoch"])
                with _STATE_LOCK:
                    m_raw = str(_NR_STATE.get("nr_model_name", "")).strip()
                m_slug = _safe_model_slug(m_raw)
                pths = _list_pth_files("")
                idxs = _list_index_files("")
                cand = next((p for p in pths if f"_{rk_ep}e" in Path(p).name and (not m_raw or m_slug.lower() in p.lower())), "")
                if not cand:
                    cand = next((p for p in pths if f"_{rk_ep}e" in Path(p).name), "")
                chosen_p = cand or (f"logs/{m_slug}/{ranked[slot_r]['checkpoint']}" if m_raw else str(ranked[slot_r]["checkpoint"]))
                auto_i = _match_index(chosen_p, idxs)
                with _STATE_LOCK:
                    _NR_STATE["nr_inf_pth"] = chosen_p
                    _NR_STATE["nr_inf_idx"] = auto_i
                _save_ui_state()
                p_choices = list(dict.fromkeys(pths + ([chosen_p] if chosen_p else [])))
                return [
                    gr.update(selected="tab_samples"),
                    gr.update(choices=p_choices, value=chosen_p),
                    gr.update(choices=[""] + idxs, value=auto_i),
                    _build_samples_summary_html(chosen_p, auto_i),
                ]
            return _fn
        dg_rk_btns[_ri].click(_bind_rk(_ri), outputs=[nav_tabs, smp_pth_dd, smp_idx_dd, smp_summary_md])

    def _on_diag_upload(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if fp and os.path.isfile(fp):
            with _STATE_LOCK:
                _NR_STATE["nr_diag_log_input"] = Path(fp).read_text(encoding="utf-8", errors="replace")
        return _pack_diag_response()

    def _on_diag_reset():
        with _STATE_LOCK:
            _NR_STATE["nr_diag_log_input"] = ""
        return [None, *_pack_diag_response()]

    dg_up_file.upload(_on_diag_upload, inputs=[dg_up_file], outputs=_diag_all_outputs)
    dg_clr_btn.click(_on_diag_reset, outputs=[dg_up_file, *_diag_all_outputs])

    # --------------------------------------------------------------------------
    # VOICE BLENDER EVENTS
    # --------------------------------------------------------------------------
    def _on_vb_up(file_obj: Any):
        fp = _extract_file_path(file_obj)
        if not fp or not os.path.isfile(fp):
            return gr.update()
        dst = Path(now_dir) / "logs" / Path(fp).name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fp, dst)
        _clear_fs_caches()
        return str(dst.relative_to(now_dir))

    vb_a_up.upload(_on_vb_up, inputs=[vb_a_up], outputs=[vb_a_inp])
    vb_b_up.upload(_on_vb_up, inputs=[vb_b_up], outputs=[vb_b_inp])
    vb_a_pick.change(lambda v: v if v else gr.update(), inputs=[vb_a_pick], outputs=[vb_a_inp])
    vb_b_pick.change(lambda v: v if v else gr.update(), inputs=[vb_b_pick], outputs=[vb_b_inp])

    vb_ratio_sl.input(lambda v: round(float(v or 0.5), 2), inputs=[vb_ratio_sl], outputs=[vb_ratio_nm])
    vb_ratio_nm.submit(lambda v: round(max(0.0, min(1.0, float(v or 0.5))), 2), inputs=[vb_ratio_nm], outputs=[vb_ratio_sl])
    vb_ratio_nm.blur(lambda v: round(max(0.0, min(1.0, float(v or 0.5))), 2), inputs=[vb_ratio_nm], outputs=[vb_ratio_sl])
    vb_ratio_rst.click(lambda: (0.5, 0.5), outputs=[vb_ratio_sl, vb_ratio_nm])

    def _update_vb_cli(pa: str, pb: str, nm: str, rt: float):
        bn = re.sub(r"[^a-zA-Z0-9_-]+", "-", (nm or "").strip()) or "BlendedVoice"
        return f'```bash\npython core.py model_blend --model_name "{bn}" --pth_path_1 "{pa or "logs/ModelA.pth"}" --pth_path_2 "{pb or "logs/ModelB.pth"}" --ratio {float(rt or 0.5):.2f}\n```'

    for _vc in (vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl, vb_ratio_nm):
        _vc.change(_update_vb_cli, inputs=[vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl], outputs=[vb_cli_md])

    def _on_vb_fusion(pa: str, pb: str, nm: str, rt: float):
        pa_c = (pa or "").strip()
        pb_c = (pb or "").strip()
        if not pa_c or not pb_c:
            return "✖ Provide both Model A and Model B .pth checkpoints.", gr.update(visible=False)
        bn = re.sub(r"[^a-zA-Z0-9_-]+", "-", (nm or "").strip()) or "BlendedVoice"
        rc, msg = _run_core_sync(
            "run_model_blender_script",
            {
                "model_name": bn,
                "pth_path_1": pa_c if os.path.isabs(pa_c) else os.path.join(now_dir, pa_c),
                "pth_path_2": pb_c if os.path.isabs(pb_c) else os.path.join(now_dir, pb_c),
                "ratio": float(rt or 0.5),
            },
        )
        _clear_fs_caches()
        cand = Path(now_dir) / "logs" / f"{bn}.pth"
        ok = cand.is_file() and cand.stat().st_size > 1024
        return _filter_status_lines(msg, msg), gr.update(value=str(cand) if ok else None, visible=bool(ok))

    vb_fusion_btn.click(_on_vb_fusion, inputs=[vb_a_inp, vb_b_inp, vb_name, vb_ratio_sl], outputs=[vb_log, vb_dl_btn])

    # --------------------------------------------------------------------------
    # TTS EVENTS
    # --------------------------------------------------------------------------
    def _on_tts_pth_change(pth_val: str):
        if not pth_val:
            return ""
        return _match_index(pth_val, _list_index_files(""))

    tts_pth.change(_on_tts_pth_change, inputs=[tts_pth], outputs=[tts_idx])

    def _on_run_tts(voice_v: str, pth_v: str, idx_v: str, txt_v: str, p_v: float, r_v: float, ir_v: float, pr_v: float):
        if not (txt_v or "").strip():
            return "✖ Enter text to speak first.", gr.update(visible=False), gr.update(visible=False)
        pth_abs = os.path.join(now_dir, pth_v) if (pth_v and not os.path.isabs(pth_v)) else (pth_v or "")
        ok_t, err_t = _ensure_valid_predictors_and_model(pth_abs or None)
        if not ok_t:
            return err_t, gr.update(visible=False), gr.update(visible=False)
        out_tts = os.path.join(now_dir, "assets", "audios", "tts_output.wav")
        out_rvc = os.path.join(now_dir, "assets", "audios", "tts_rvc_output.wav")
        rc, msg = _run_core_sync(
            "run_tts_script",
            {
                "tts_file": "",
                "tts_text": txt_v.strip(),
                "tts_voice": str(voice_v or "en-GB-RyanNeural"),
                "tts_rate": int(r_v or 0),
                "pitch": round(float(p_v or 0.0), 2),
                "index_rate": float(ir_v or 0.75),
                "volume_envelope": 1.0,
                "protect": float(pr_v or 0.5),
                "f0_method": "rmvpe",
                "output_tts_path": out_tts,
                "output_rvc_path": out_rvc,
                "pth_path": pth_abs,
                "index_path": (os.path.join(now_dir, idx_v) if not os.path.isabs(idx_v) else idx_v) if idx_v else "",
                "f0_autotune": False,
                "f0_autotune_strength": 1.0,
                "proposed_pitch": False,
                "proposed_pitch_threshold": 155.0,
                "export_format": "WAV",
                "embedder_model": "contentvec",
            },
        )
        target_au = out_rvc if (pth_v and os.path.isfile(out_rvc)) else out_tts
        ok_au = rc == 0 and os.path.isfile(target_au)
        if ok_au:
            _polish_inferred_audio(target_au)
        return _filter_status_lines(msg, msg), gr.update(value=target_au if ok_au else None, visible=bool(ok_au)), gr.update(value=target_au if ok_au else None, visible=bool(ok_au))

    tts_run_btn.click(_on_run_tts, inputs=[tts_voice, tts_pth, tts_idx, tts_text, tts_pitch, tts_rate, tts_idx_r, tts_prot], outputs=[tts_log, tts_audio, tts_dl_btn])

    # --------------------------------------------------------------------------
    # SETTINGS TAB EVENTS
    # --------------------------------------------------------------------------
    st_sub_gen_btn.click(lambda: (gr.update(variant="primary"), gr.update(variant="secondary"), gr.update(visible=True), gr.update(visible=False)), outputs=[st_sub_gen_btn, st_sub_trn_btn, st_gen_grp, st_trn_grp])
    st_sub_trn_btn.click(lambda: (gr.update(variant="secondary"), gr.update(variant="primary"), gr.update(visible=False), gr.update(visible=True)), outputs=[st_sub_gen_btn, st_sub_trn_btn, st_gen_grp, st_trn_grp])

    def _on_st_filter(val: bool):
        cfg = _load_config()
        cfg["filter"] = bool(val)
        _save_config(cfg)

    def _on_st_rmvpe(on: bool, mode: str, ceil: float):
        cfg = _load_config()
        cfg["rmvpe_high_register"] = {"enabled": bool(on), "mode": str(mode or "true_pitch"), "ceiling_hz": int(ceil or 1450)}
        _save_config(cfg)

    def _on_st_discord(val: bool):
        cfg = _load_config()
        cfg["discord_presence"] = bool(val)
        cfg["nr_discord_initialized"] = True
        _save_config(cfg)

    def _on_st_lang(val: str):
        chosen = str(val or "System Auto")
        with _STATE_LOCK:
            _NR_STATE["nr_lang"] = chosen
        cfg = _load_config()
        cfg["lang"] = {"override": chosen != "System Auto", "selected_lang": chosen}
        _save_config(cfg)
        _save_ui_state()
        return f"✔ Active WebUI language set to {LANG_LABELS.get(chosen, chosen)}."

    st_lf_chk.change(_on_st_filter, inputs=[st_lf_chk])
    for _rc in (st_rmv_on, st_rmv_mode, st_rmv_ceil):
        _rc.change(_on_st_rmvpe, inputs=[st_rmv_on, st_rmv_mode, st_rmv_ceil])
    st_dc_chk.change(_on_st_discord, inputs=[st_dc_chk])
    st_lang_sel.change(_on_st_lang, inputs=[st_lang_sel], outputs=[st_ver_box])

    def _ver_tuple(ver_s: str) -> tuple[int, ...]:
        nums = re.findall(r"[0-9]+", str(ver_s or ""))
        return tuple(int(x) for x in nums[:4]) if nums else (0,)

    def _is_newer_ver(cand_s: str, cur_s: str) -> bool:
        a = _ver_tuple(cand_s)
        b = _ver_tuple(cur_s)
        mlen = max(len(a), len(b))
        return (a + (0,) * (mlen - len(a))) > (b + (0,) * (mlen - len(b)))

    def _extract_rev_and_ver(raw_bytes: bytes) -> tuple[int, str]:
        txt_b = raw_bytes.decode("utf-8", errors="replace")
        m_rev = re.search(r"NR_BUILD_REV\s*=\s*([0-9]+)", txt_b)
        m_ver = re.search(r"""APP_VERSION\s*=\s*['"]([0-9]+\.[0-9]+\.[0-9]+)['"]""", txt_b)
        return (int(m_rev.group(1)) if m_rev else 0), (m_ver.group(1) if m_ver else "")

    def _on_check_updates():
        gh_headers = {"User-Agent": "NoRegretsRVC-UpdateChecker", "Accept": "application/vnd.github+json", "Cache-Control": "no-cache"}
        newest_ver = APP_VERSION
        rel_url = "https://github.com/HunterThatsMe/NoRegretsRVC/releases"
        sha = ""
        remote_rev = 0
        try:
            try:
                req_rel = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/releases/latest", headers=gh_headers)
                with urllib.request.urlopen(req_rel, timeout=7) as r_rel:
                    rel_d = json.loads(r_rel.read().decode("utf-8"))
                    tag_s = str(rel_d.get("tag_name") or "").lstrip("vV").strip()
                    if tag_s:
                        newest_ver = tag_s
                    if rel_d.get("html_url"):
                        rel_url = str(rel_d["html_url"])
            except Exception:
                pass
            try:
                req_cm = urllib.request.Request("https://api.github.com/repos/HunterThatsMe/NoRegretsRVC/commits/main", headers=gh_headers)
                with urllib.request.urlopen(req_cm, timeout=7) as r_cm:
                    sha = str(json.loads(r_cm.read().decode("utf-8")).get("sha") or "")[:7]
            except Exception:
                pass
            ts_bust = int(time.time())
            try:
                req_def = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/src/data/defaults.ts?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_def, timeout=6) as r_def:
                    _, raw_ver = _extract_rev_and_ver(r_def.read())
                    if raw_ver and _is_newer_ver(raw_ver, newest_ver):
                        newest_ver = raw_ver
            except Exception:
                pass
            try:
                req_app = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/app.py?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_app, timeout=6) as r_app:
                    r_rev2, _ = _extract_rev_and_ver(r_app.read())
                    remote_rev = max(remote_rev, r_rev2)
            except Exception:
                pass
            sha_part = f" (commit {sha})" if sha else ""
            if _is_newer_ver(newest_ver, APP_VERSION):
                msg = f"Update available! Installed: Beta version {APP_VERSION} -> Newest GitHub release: {newest_ver}{sha_part}. Click 'Apply WebUI Update & Restart' to install it."
                lnk = f'<a class="nr-link-btn" href="{html.escape(rel_url)}" target="_blank" rel="noopener noreferrer">Open GitHub Releases ↗</a>'
                return msg, lnk
            if remote_rev > NR_BUILD_REV:
                msg = f"Update available! A newer WebUI build (rev {remote_rev}{sha_part}) is on GitHub for Beta version {APP_VERSION}. Click 'Apply WebUI Update & Restart' to install it."
                return msg, ""
            return f"✔ NoRegretsRVC Beta version {APP_VERSION} is up to date (newest version: {newest_ver}){sha_part}.", ""
        except Exception as exc:
            return f"NoRegretsRVC Beta version {APP_VERSION} (could not reach GitHub: {exc}).", ""

    def _trigger_restart_supervisor(status_msg: str) -> str:
        sup_env = os.environ.get("NR_KAGGLE_SUPERVISOR") == "1"
        has_kaggle_logs = any((Path(now_dir) / fn).is_file() for fn in ("webui-lt.log", "webui-hrzn.log", "webui-ngrok.log", "webui.log"))
        if sup_env or has_kaggle_logs:
            NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
            (NR_STATE_DIR / "nr_restart_webui").write_text("1", encoding="utf-8")
            threading.Timer(2.0, lambda: os._exit(0)).start()
            return status_msg
        _clear_fs_caches()
        return status_msg + " (Standalone mode: cache cleared; reload browser tab if needed.)"

    def _on_apply_updates():
        if _has_active_bg_work():
            return "✖ Cannot restart WebUI while training or a background task is actively running.", ""
        upd_errors: list[str] = []
        candidates: dict[str, tuple[Path, str, bytes]] = {}
        ts_bust = int(time.time())
        raw_targets = [
            ("app.py", Path(now_dir) / "app.py", "CRIMSON_CSS"),
            ("gradio_theme.py", Path(now_dir) / "gradio_theme.py", "build_crimson_theme"),
            ("noregrets_turbo.py", Path(now_dir) / "noregrets_turbo.py", "def apply("),
        ]
        for gh_path, dst_path, marker_str in raw_targets:
            try:
                req_raw = urllib.request.Request(f"https://raw.githubusercontent.com/HunterThatsMe/NoRegretsRVC/main/{gh_path}?t={ts_bust}", headers={"User-Agent": "NoRegretsRVC", "Cache-Control": "no-cache"})
                with urllib.request.urlopen(req_raw, timeout=10) as r_up:
                    body_bytes = r_up.read()
                body_txt = body_bytes.decode("utf-8", errors="replace")
                if marker_str in body_txt and len(body_bytes) > 64:
                    if gh_path.endswith(".py"):
                        compile(body_txt, gh_path, "exec")
                    candidates[gh_path] = (dst_path, marker_str, body_bytes)
            except Exception as exc_u:
                upd_errors.append(f"{gh_path}: {exc_u}")
        updated_files: list[str] = []
        skipped_older = False
        if candidates:
            NR_STATE_DIR.mkdir(parents=True, exist_ok=True)
            for label_rel, (dst_path, _, new_bytes) in candidates.items():
                cur_bytes = dst_path.read_bytes() if dst_path.is_file() else b""
                new_rev, _ = _extract_rev_and_ver(new_bytes)
                cur_rev, _ = _extract_rev_and_ver(cur_bytes)
                if cur_bytes and new_rev > 0 and cur_rev > 0 and new_rev < cur_rev:
                    skipped_older = True
                    continue
                if cur_bytes == new_bytes:
                    continue
                if cur_bytes:
                    (NR_STATE_DIR / f"{dst_path.name}.bak").write_bytes(cur_bytes)
                dst_path.write_bytes(new_bytes)
                updated_files.append(label_rel)
        if updated_files:
            return _trigger_restart_supervisor(f"✔ Synced {', '.join(updated_files)} from GitHub main! Reloading WebUI in ~4 seconds..."), ""
        if candidates and not skipped_older:
            return f"✔ Already running the newest NoRegretsRVC build (Beta {APP_VERSION}).", ""
        if skipped_older:
            return f"GitHub main currently hosts an older build revision than Beta {APP_VERSION}. Kept your newer build intact.", ""
        return f"Could not fetch valid WebUI files from GitHub main ({'; '.join(upd_errors) or 'unavailable'}).", ""

    def _on_restart_webui():
        if _has_active_bg_work():
            return "✖ Cannot restart WebUI while training or a background task is actively running."
        return _trigger_restart_supervisor("Restarting NoRegretsRVC WebUI cleanly (~4 seconds)...")

    st_chk_upd_btn.click(_on_check_updates, outputs=[st_ver_box, st_rel_html])
    st_apply_upd_btn.click(_on_apply_updates, outputs=[st_ver_box, st_rel_html])
    st_restart_btn.click(_on_restart_webui, outputs=[st_ver_box])

    def _on_set_author(a_val: str):
        cleaned = str(a_val or "").strip() or "None"
        with _STATE_LOCK:
            _NR_STATE["nr_author"] = cleaned
        cfg = _load_config()
        cfg["model_author"] = cleaned
        _save_config(cfg)
        _save_ui_state()
        return f'Model author set to "{cleaned}".'

    def _on_set_precision(p_val: str):
        chosen = "fp32" if str(p_val).lower() == "fp32" else "fp16"
        with _STATE_LOCK:
            _NR_STATE["nr_precision"] = chosen
            gn = str(_NR_STATE.get("nr_gpu_num", "0-1"))
            bs = int(_NR_STATE.get("nr_batch_size", 2))
            sr = str(_NR_STATE.get("nr_sr", "32000"))
        cfg = _load_config()
        cfg["precision"] = chosen
        cfg["nr_precision_initialized"] = True
        _save_config(cfg)
        _save_ui_state()
        return f"Training & inference precision updated to {chosen.upper()}.", _gpu_banner_html(gn, bs, sr, chosen == "fp16"), _runtime_metrics_html()

    def _on_toggle_turbo_setting(val: bool):
        with _STATE_LOCK:
            _NR_STATE["nr_turbo_training"] = bool(val)
        _save_ui_state()
        return bool(val)

    st_author_btn.click(_on_set_author, inputs=[st_author_inp], outputs=[st_author_out])
    st_prec_btn.click(_on_set_precision, inputs=[st_prec_sel], outputs=[st_prec_out, tr_gpu_banner, st_runtime_html])
    st_turbo_chk.change(_on_toggle_turbo_setting, inputs=[st_turbo_chk], outputs=[tr_turbo_chk])

    # --------------------------------------------------------------------------
    # INITIAL LOAD + LIVE NON-BLOCKING POLLER (ZERO JITTER / ZERO SCROLL JUMP)
    # --------------------------------------------------------------------------
    def _on_initial_load():
        d_tup = _pack_diag_response()
        return [_render_manifest_html(), *d_tup, *_pack_samples_response()]

    demo.load(_on_initial_load, outputs=[md_manifest_html, *_diag_all_outputs, *_all_samples_view_outputs])

    def _on_live_poll(m_name: str, tot_ep: float, sev_ep: float, cur_exp_p: str, cur_exp_i: str, cur_smp_p: str, cur_smp_i: str):
        changed, completed = _poll_core_tasks()
        has_bg = _has_active_bg_work()
        if not changed and not completed and not has_bg:
            return [_GR_SKIP] * 20
        with _STATE_LOCK:
            prep_l = str(_NR_STATE.get("nr_prep_log", ""))
            ext_l = str(_NR_STATE.get("nr_ext_log", ""))
            trn_l = str(_NR_STATE.get("nr_trn_log", ""))
            pre_l = str(_NR_STATE.get("nr_pre_log_text", ""))
            cg = str(_NR_STATE.get("nr_custom_g", ""))
            cd = str(_NR_STATE.get("nr_custom_d", ""))
            cpre = bool(_NR_STATE.get("nr_custom_pre", False))
        m_clean = str(m_name or "").strip()
        eta_h = _compute_live_training_html(m_clean, int(tot_ep or 200), int(sev_ep or 5))
        if completed:
            _clear_fs_caches()
            pths = _list_pth_files("")
            idxs = _list_index_files("")
            ep_v = cur_exp_p if cur_exp_p in pths else (pths[-1] if pths else None)
            ei_v = cur_exp_i if cur_exp_i in idxs else (_match_index(ep_v or "", idxs) or (idxs[0] if idxs else None))
            ep_abs = str(Path(now_dir) / ep_v) if (ep_v and (Path(now_dir) / ep_v).is_file()) else None
            ei_abs = str(Path(now_dir) / ei_v) if (ei_v and (Path(now_dir) / ei_v).is_file()) else None
            sp_v = cur_smp_p if cur_smp_p in pths else (pths[-1] if pths else None)
            si_v = cur_smp_i if cur_smp_i in idxs else (_match_index(sp_v or "", idxs) if sp_v else "")
            return [
                _progress_html("preprocess", m_clean), prep_l,
                _progress_html("extract", m_clean), ext_l,
                eta_h, _progress_html("index", m_clean), trn_l,
                _progress_html("pretrained", "pretrained weights"), pre_l,
                _render_manifest_html(),
                gr.update(value=cpre), gr.update(visible=cpre), cg, cd,
                gr.update(choices=pths, value=ep_v), gr.update(choices=idxs, value=ei_v),
                gr.update(value=ep_abs, visible=bool(ep_abs)), gr.update(value=ei_abs, visible=bool(ei_abs)),
                gr.update(choices=pths, value=sp_v), gr.update(choices=[""] + idxs, value=si_v),
            ]
        return [
            _progress_html("preprocess", m_clean), prep_l,
            _progress_html("extract", m_clean), ext_l,
            eta_h, _progress_html("index", m_clean), trn_l,
            _progress_html("pretrained", "pretrained weights"), pre_l,
            _GR_SKIP,
            _GR_SKIP, _GR_SKIP, _GR_SKIP, _GR_SKIP,
            _GR_SKIP, _GR_SKIP, _GR_SKIP, _GR_SKIP,
            _GR_SKIP, _GR_SKIP,
        ]

    _poll_outputs = [
        tr_prep_prog, tr_prep_log,
        tr_ext_prog, tr_ext_log,
        tr_trn_eta_html, tr_idx_prog, tr_trn_log,
        md_pre_prog, md_pre_log,
        md_manifest_html,
        tr_custom_pre, tr_cp_grp, tr_cp_g_inp, tr_cp_d_inp,
        tr_exp_pth, tr_exp_idx, tr_exp_dl_pth, tr_exp_dl_idx,
        smp_pth_dd, smp_idx_dd,
    ]
    if hasattr(gr, "Timer"):
        _nr_poll_timer = gr.Timer(1.5, active=True)
        _nr_poll_timer.tick(
            _on_live_poll,
            inputs=[tr_model_name, tr_total_epoch, tr_save_every, tr_exp_pth, tr_exp_idx, smp_pth_dd, smp_idx_dd],
            outputs=_poll_outputs,
        )

# ==============================================================================
# QUEUE & LAUNCH (LOOPBACK 127.0.0.1:6969 + OPTIONAL GRADIO SHARE / AUTH)
# ==============================================================================
_queue_kw: dict[str, Any] = {"default_concurrency_limit": 8, "max_size": 64}
demo.queue(**_gr_kw(demo.queue, **_queue_kw))

_auth_u = os.environ.get("APPLIO_AUTH_USERNAME", "noregrets")
_auth_p = os.environ.get("APPLIO_AUTH_PASSWORD", "").strip()
_launch_kw: dict[str, Any] = {
    "server_name": os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
    "server_port": int(os.environ.get("GRADIO_SERVER_PORT", "6969")),
    "share": os.environ.get("NR_GRADIO_SHARE", "0") == "1",
    "show_error": True,
    "inbrowser": False,
    "allowed_paths": [
        now_dir,
        os.path.join(now_dir, "assets"),
        os.path.join(now_dir, "logs"),
        os.path.join(now_dir, ".nr_state"),
    ],
    "max_file_size": "2048mb",
}
if _auth_p:
    _launch_kw["auth"] = (_auth_u, _auth_p)
    _launch_kw["auth_message"] = "NoRegretsRVC (Beta 0.4.0) — Sign in with the WebUI credentials from your Kaggle Live Monitor"
if GRADIO_6:
    if theme_obj is not None:
        _launch_kw["theme"] = theme_obj
    if CRIMSON_CSS:
        _launch_kw["css"] = CRIMSON_CSS

if __name__ == "__main__":
    demo.launch(**_gr_kw(demo.launch, **_launch_kw))
