/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["upside-down"] = {
  "id": "upside-down",
  "label": "The Upside-Down Garden",
  "lang": "en",
  "title": "The Upside-Down Garden.",
  "subtitle": "Where the edges are only the beginning",
  "kicker": "FULL CIRCLE / Gravity has other plans",
  "lede": "Here, roots grow towards the sky and the garden begins at its outer rim. Some spirals turn the wrong way. The seeds still obey mathematics; they just obey a different rule.",
  "composer": "Unplant an idea.",
  "customTitle": "A most improbable garden",
  "theme": {
    "paper": "#e6e8df",
    "ink": "#283f3b",
    "muted": "#54675f",
    "line": "#b7c6bd",
    "accent": "#86516f",
    "panel": "#f3f4ec"
  },
  "palettes": {
    "inverse": [
      "#e4ca86",
      "#a5b49a",
      "#668e91",
      "#776886",
      "#493e68"
    ],
    "root": [
      "#cda98a",
      "#9b6f61",
      "#7b626f",
      "#637f7a",
      "#b6c9a9"
    ],
    "negative": [
      "#e9eed9",
      "#9bb8b2",
      "#537e82",
      "#464a70",
      "#c8a1c1"
    ],
    "gravity": [
      "#edc49a",
      "#ce8d9c",
      "#9d89bb",
      "#729cac",
      "#7dc1aa"
    ],
    "echo": [
      "#d8e4cc",
      "#9bc9c0",
      "#659c9b",
      "#626990",
      "#b69ac4"
    ],
    "shadow": [
      "#ede0d0",
      "#c1adb0",
      "#8b818e",
      "#5b6779",
      "#354c50"
    ],
    "paradox": [
      "#dcb76d",
      "#a7bc89",
      "#6da39c",
      "#a199c5",
      "#c58b9d",
      "#e1d0ba",
      "#7393ae"
    ]
  },
  "paletteLabels": {
    "inverse": "Reversed sunrise",
    "root": "Roots in the sky",
    "negative": "The photographic negative",
    "gravity": "Borrowed gravity",
    "echo": "Echoes of the rim",
    "shadow": "An impossible shadow",
    "paradox": "Seven contradictions"
  },
  "papers": {
    "mist": [
      "#e8ece3",
      "#283f3b"
    ],
    "void": [
      "#202a35",
      "#e7dfce"
    ],
    "plum": [
      "#302b3d",
      "#e8e1ef"
    ],
    "sage": [
      "#dce3ce",
      "#314945"
    ],
    "invertedInk": [
      "#101f24",
      "#d2e6d9"
    ]
  },
  "paperLabels": {
    "mist": "Suspended mist",
    "void": "The other side",
    "plum": "A violet sky",
    "sage": "Pale moss",
    "invertedInk": "Inverted ink"
  },
  "shapes": {
    "falling": {
      "label": "Upward raindrop",
      "path": "M0 -1.35C.4 -.7 1.03 -.18 1.03 .38A1.03 1.03 0 0 1 -1.03 .38C-1.03 -.18 -.4 -.7 0 -1.35Z"
    },
    "root": {
      "label": "Forked root",
      "path": "M-.13 -1.3H.13V-.32L.81 .55 .62 .7 .13 .15V1.1H-.13V.15L-.62 .7 -.81 .55 -.13 -.32Z"
    },
    "hook": {
      "label": "Impossible hook",
      "path": "M-.8 -1.1H.8V.12A.8 .8 0 0 1 -.8 .12V-.15H-.32V.12A.32 .32 0 0 0 .32 .12V-.62H-.8Z"
    },
    "hourglass": {
      "label": "Hourglass",
      "path": "M-.93 -1.06H.93L.22 0 .93 1.06H-.93L-.22 0Z"
    },
    "wing": {
      "label": "Mirrored wings",
      "path": "M0 0C-.42 -1.3 -1.45 -1.15 -1.08 -.15C-1.45 .7 -.48 1.32 0 0Z M0 0C.42 -1.3 1.45 -1.15 1.08 -.15C1.45 .7 .48 1.32 0 0Z"
    },
    "brokenRing": {
      "label": "Open orbit",
      "path": "M.74 -.74A1.05 1.05 0 1 0 .74 .74L.46 .46A.65 .65 0 1 1 .46 -.46Z"
    }
  },
  "mixed": [
    "falling",
    "root",
    "hook",
    "hourglass",
    "wing",
    "brokenRing",
    "diamond"
  ],
  "descriptions": {
    "sunflower": "A golden-angle garden growing from the rim inward",
    "eccentric": "The familiar spiral winds in the opposite direction",
    "prime": "Prime-numbered roots · from the rim inward",
    "spiral": "Linear inward radius · reversed winding",
    "porcelain": "Reflected geometry · concentric echoes",
    "confetti": "Seven improbable forms · inward and reflected"
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "falling",
    "orientation": "radial",
    "sides": 5,
    "size": 1,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "inverse",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "void",
    "guides": "none",
    "annotation": true,
    "duration": 8,
    "title": "The Edge of the Beginning",
    "growthRule": "inward"
  },
  "presets": {
    "sunflower": {
      "title": "The Edge of the Beginning",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "falling",
      "orientation": "radial",
      "size": 1,
      "sizeMode": "equal",
      "palette": "inverse",
      "colorMode": "radial",
      "paper": "void",
      "growthRule": "inward"
    },
    "eccentric": {
      "title": "The Left-Handed Spiral",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "hook",
      "orientation": "radial",
      "size": 0.95,
      "palette": "negative",
      "colorMode": "modulo",
      "modulus": 5,
      "paper": "mist",
      "growthRule": "mirror"
    },
    "prime": {
      "title": "The Roots of Chosen Numbers",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "root",
      "orientation": "fixed",
      "size": 1.45,
      "palette": "root",
      "colorMode": "radial",
      "paper": "plum",
      "growthRule": "inward"
    },
    "spiral": {
      "title": "Gravity Takes a Holiday",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "hourglass",
      "orientation": "tangent",
      "size": 1.05,
      "palette": "gravity",
      "colorMode": "radial",
      "paper": "invertedInk",
      "growthRule": "inwardMirror"
    },
    "porcelain": {
      "title": "The Echo on the Other Side",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "brokenRing",
      "orientation": "radial",
      "size": 1.1,
      "palette": "echo",
      "colorMode": "rings",
      "bands": 8,
      "paper": "sage",
      "growthRule": "mirror"
    },
    "confetti": {
      "title": "A Festival of Contradictions",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "paradox",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "void",
      "growthRule": "inwardMirror"
    }
  }
};
