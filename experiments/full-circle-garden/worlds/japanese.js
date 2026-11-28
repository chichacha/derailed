/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["japanese"] = {
  "id": "japanese",
  "label": "数の庭 · Japanese garden",
  "lang": "ja",
  "title": "数の庭",
  "subtitle": "The Garden of Quiet Numbers",
  "kicker": "数が描く、成長のかたち",
  "lede": "ひと粒の種、ひとつの角度。数の規則から生まれる庭を、螺旋がほどけるように育ててみよう。",
  "ledeEn": "A seed, an angle, a little space. Wander through a garden of numbers inspired by Japanese paper, ceramics, flowers and seasonal color.",
  "composer": "ひらめきの種をまこう。",
  "customTitle": "あなただけの庭",
  "theme": {
    "paper": "#f2eee3",
    "ink": "#263f50",
    "muted": "#586c73",
    "line": "#d1cec1",
    "accent": "#a34c40",
    "panel": "#fcf8ee"
  },
  "palettes": {
    "matcha": [
      "#ebd8a3",
      "#b7bd77",
      "#7e925c",
      "#496d51",
      "#304f44"
    ],
    "kaki": [
      "#f5d8a1",
      "#d9a45e",
      "#bd6b45",
      "#9c4941",
      "#643b3b"
    ],
    "sakura": [
      "#f0d7cf",
      "#dca9ae",
      "#b97891",
      "#86566e",
      "#513d58"
    ],
    "ai": [
      "#bfd5df",
      "#86aabe",
      "#4f7898",
      "#2c527a",
      "#17374f"
    ],
    "sumi": [
      "#d3d0c8",
      "#a5a4a0",
      "#717b7c",
      "#4a5659",
      "#273638"
    ],
    "murasaki": [
      "#e3d5e8",
      "#b8a4cb",
      "#8b83ad",
      "#6e668f",
      "#4c465f"
    ],
    "matsuri": [
      "#c95240",
      "#d8a34f",
      "#668361",
      "#446c91",
      "#b58bac",
      "#e0bdb0",
      "#536b6f"
    ]
  },
  "papers": {
    "washi": [
      "#f3eee2",
      "#263f50"
    ],
    "sumiPaper": [
      "#242b30",
      "#eee4cd"
    ],
    "aiPaper": [
      "#172e42",
      "#e5dfce"
    ],
    "sakuraPaper": [
      "#f6e9e5",
      "#583c50"
    ],
    "teaPaper": [
      "#e9e8d7",
      "#304f44"
    ]
  },
  "paletteLabels": {
    "matcha": "抹茶と若葉 · Matcha",
    "kaki": "柿と紅葉 · Persimmon",
    "sakura": "桜 · Sakura",
    "ai": "藍と染付 · Indigo",
    "sumi": "墨の濃淡 · Sumi",
    "murasaki": "藤と紫 · Wisteria",
    "matsuri": "祭りの色 · Festival"
  },
  "paperLabels": {
    "washi": "和紙 · Washi",
    "sumiPaper": "墨色 · Sumi ink",
    "aiPaper": "藍色 · Indigo night",
    "sakuraPaper": "桜色 · Sakura paper",
    "teaPaper": "若草 · Tea paper"
  },
  "shapes": {
    "sakura": {
      "label": "桜 · Sakura",
      "path": "M0 0 C-0.6 -0.3 -0.62 -1.06 -0.2 -1.13 L0 -0.86 0.2 -1.13 C0.62 -1.06 0.6 -0.3 0 0Z M0 0 C0.0999 -0.6633 0.8165 -0.9172 1.0129 -0.5394 L0.8179 -0.2658 1.1365 -0.159 C1.1997 0.2621 0.4707 0.4779 0 0Z M0 0 C0.6617 -0.11 1.1246 0.4931 0.826 0.7966 L0.5055 0.6958 0.5024 1.0317 C0.1215 1.222 -0.3091 0.5954 0 0Z M0 0 C0.3091 0.5954 -0.1215 1.222 -0.5024 1.0317 L-0.5055 0.6958 -0.826 0.7966 C-1.1246 0.4931 -0.6617 -0.11 0 0Z M0 0 C-0.4707 0.4779 -1.1997 0.2621 -1.1365 -0.159 L-0.8179 -0.2658 -1.0129 -0.5394 C-0.8165 -0.9172 -0.0999 -0.6633 0 0Z"
    },
    "ume": {
      "label": "梅 · Plum blossom",
      "path": "M0.1900 0.0000a.44 .44 0 1 0 .88 0a.44 .44 0 1 0 -.88 0Z M-0.2453 0.5992a.44 .44 0 1 0 .88 0a.44 .44 0 1 0 -.88 0Z M-0.9497 0.3703a.44 .44 0 1 0 .88 0a.44 .44 0 1 0 -.88 0Z M-0.9497 -0.3703a.44 .44 0 1 0 .88 0a.44 .44 0 1 0 -.88 0Z M-0.2453 -0.5992a.44 .44 0 1 0 .88 0a.44 .44 0 1 0 -.88 0Z"
    },
    "kiku": {
      "label": "菊 · Chrysanthemum",
      "path": "M0 0 Q-0.25 -0.7 0 -1.25 Q0.25 -0.7 0 0Z M0 0 Q0.1335 -0.7312 0.625 -1.0825 Q0.5665 -0.4812 0 0Z M0 0 Q0.4812 -0.5665 1.0825 -0.625 Q0.7312 -0.1335 0 0Z M0 0 Q0.7 -0.25 1.25 0 Q0.7 0.25 0 0Z M0 0 Q0.7312 0.1335 1.0825 0.625 Q0.4812 0.5665 0 0Z M0 0 Q0.5665 0.4812 0.625 1.0825 Q0.1335 0.7312 0 0Z M0 0 Q0.25 0.7 0 1.25 Q-0.25 0.7 0 0Z M0 0 Q-0.1335 0.7312 -0.625 1.0825 Q-0.5665 0.4812 0 0Z M0 0 Q-0.4812 0.5665 -1.0825 0.625 Q-0.7312 0.1335 0 0Z M0 0 Q-0.7 0.25 -1.25 0 Q-0.7 -0.25 0 0Z M0 0 Q-0.7312 -0.1335 -1.0825 -0.625 Q-0.4812 -0.5665 0 0Z M0 0 Q-0.5665 -0.4812 -0.625 -1.0825 Q-0.1335 -0.7312 0 0Z"
    },
    "asanoha": {
      "label": "麻の葉 · Hemp-leaf inspired",
      "path": "M0 -1.2L.28 -.49 .97 -.56 .56 0 .97 .56 .28 .49 0 1.2 -.28 .49 -.97 .56 -.56 0 -.97 -.56 -.28 -.49Z"
    },
    "fan": {
      "label": "扇 · Folding fan",
      "path": "M0 .85L-.95 -.4A1.5 1.5 0 0 1 .95 -.4Z"
    }
  },
  "presets": {
    "sunflower": {
      "title": "ひまわりの庭",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "kiku",
      "orientation": "radial",
      "size": 1,
      "sizeMode": "equal",
      "palette": "matcha",
      "colorMode": "radial",
      "paper": "washi"
    },
    "eccentric": {
      "title": "へそ曲がりの庭",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "asanoha",
      "orientation": "radial",
      "size": 0.95,
      "palette": "kaki",
      "colorMode": "modulo",
      "modulus": 5,
      "paper": "sumiPaper"
    },
    "prime": {
      "title": "選ばれた数の庭",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "ume",
      "orientation": "fixed",
      "size": 1.35,
      "palette": "murasaki",
      "colorMode": "radial",
      "paper": "aiPaper"
    },
    "spiral": {
      "title": "螺旋の庭",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "fan",
      "orientation": "tangent",
      "size": 1.05,
      "palette": "sumi",
      "colorMode": "radial",
      "paper": "washi"
    },
    "porcelain": {
      "title": "染付の庭",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "petal",
      "orientation": "radial",
      "size": 1.1,
      "palette": "ai",
      "colorMode": "rings",
      "bands": 8,
      "paper": "washi"
    },
    "confetti": {
      "title": "余りの祝祭",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "matsuri",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "sakuraPaper"
    }
  },
  "descriptions": {
    "sunflower": "黄金角 · 抹茶と若葉 / Golden angle",
    "eccentric": "黄金角から少し外れて / A little off the golden angle",
    "prime": "無数の種の中から、素数だけが花を咲かせる。 / Only the primes bloom",
    "spiral": "墨の螺旋 / Spirals in ink",
    "porcelain": "藍色の花びら / Indigo petals",
    "confetti": "余りが舞う花吹雪 / Remainders in bloom"
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "kiku",
    "orientation": "radial",
    "sides": 5,
    "size": 1,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "matcha",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "washi",
    "guides": "none",
    "annotation": true,
    "duration": 8
  },
  "mixed": [
    "sakura",
    "ume",
    "kiku",
    "asanoha",
    "fan",
    "petal",
    "diamond"
  ]
};
