/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["midnight"] = {
  "id": "midnight",
  "label": "The Garden After Midnight",
  "lang": "en",
  "title": "The Garden After Midnight.",
  "subtitle": "A nocturnal atlas of impossible flowers",
  "kicker": "FULL CIRCLE / When the garden sleeps",
  "lede": "Some flowers wait for the light to disappear. Follow the orbits, collect the wandering stars, and grow a small piece of the night sky. Every constellation begins with a number.",
  "composer": "Sow a little starlight.",
  "customTitle": "An uncharted constellation",
  "theme": {
    "paper": "#e9e6ee",
    "ink": "#202b45",
    "muted": "#505c73",
    "line": "#c5c4d0",
    "accent": "#735080",
    "panel": "#f5f2f7"
  },
  "palettes": {
    "starlight": [
      "#49678b",
      "#829bc3",
      "#c3d2e8",
      "#f1e4b9",
      "#d8b777"
    ],
    "nebula": [
      "#b7a1df",
      "#ce8ebe",
      "#8e79c1",
      "#7199c9",
      "#91d0ce"
    ],
    "comet": [
      "#4d70a4",
      "#80b5dc",
      "#c5e3ed",
      "#f2e4c3",
      "#f1bb73"
    ],
    "lunar": [
      "#65748d",
      "#a7b4c4",
      "#e0e4e9",
      "#fff6dc"
    ],
    "eclipse": [
      "#b68665",
      "#e2bd79",
      "#f5e3b6",
      "#a5a4c5",
      "#7188b6"
    ],
    "aurora": [
      "#458b8a",
      "#7dc5b0",
      "#bfdca8",
      "#89a8e2",
      "#b698d7"
    ],
    "atlas": [
      "#e8ca8a",
      "#8caac9",
      "#d8d4ed",
      "#c78f9d",
      "#8cbcaf",
      "#f0e8c8",
      "#a79bc6"
    ]
  },
  "paletteLabels": {
    "starlight": "Starlight · old gold & silver",
    "nebula": "Nebula · violet & rose",
    "comet": "Comet tail · ice & amber",
    "lunar": "Moonlight · silver & pearl",
    "eclipse": "Eclipse · copper corona",
    "aurora": "Aurora · mint & indigo",
    "atlas": "Celestial atlas · seven inks"
  },
  "papers": {
    "night": [
      "#121d32",
      "#eee6cb"
    ],
    "deep": [
      "#09121e",
      "#d5e1f1"
    ],
    "violet": [
      "#252139",
      "#e9dff3"
    ],
    "dawn": [
      "#f1e8df",
      "#30364d"
    ],
    "observatory": [
      "#182b35",
      "#d7e4d9"
    ]
  },
  "paperLabels": {
    "night": "Midnight blue",
    "deep": "Deep space",
    "violet": "Violet twilight",
    "dawn": "Pale dawn",
    "observatory": "Observatory green"
  },
  "shapes": {
    "spark": {
      "label": "Four-point star",
      "path": "M0 -1.3L.26 -.26 1.3 0 .26 .26 0 1.3 -.26 .26 -1.3 0 -.26 -.26Z"
    },
    "crescent": {
      "label": "Crescent moon",
      "path": "M.48 -1.08A1.15 1.15 0 1 0 .48 1.08A1.22 1.22 0 0 1 .48 -1.08Z"
    },
    "cometMark": {
      "label": "Comet",
      "path": "M.85 -1.05C1.18 -.72 .78 -.25 .32 .02L-1.2 1.16 -.22 -.43C.15 -.92 .52 -1.38 .85 -1.05Z"
    },
    "planet": {
      "label": "Ringed planet",
      "path": "M0 -.76A.76 .76 0 1 0 0 .76A.76 .76 0 1 0 0 -.76Z M-1.27 .25Q0 -.65 1.27 -.25L1.32 -.04Q0 -.42 -1.22 .48Z"
    },
    "eclipseMark": {
      "label": "Eclipse corona",
      "path": "M0 -1.15A1.15 1.15 0 1 0 0 1.15A1.15 1.15 0 1 0 0 -1.15Z M0 -.82A.82 .82 0 1 1 0 .82A.82 .82 0 1 1 0 -.82Z M-.12 -1.4H.12V-.96H-.12Z"
    },
    "constellation": {
      "label": "Constellation",
      "path": "M-.95 -.75L.12 -.3 .8 .63 .62 .78 -.02 -.12 -.87 -.55Z M-.95 -1A.25 .25 0 1 0 -.95 -.5A.25 .25 0 1 0 -.95 -1Z M.1 -.55A.25 .25 0 1 0 .1 -.05A.25 .25 0 1 0 .1 -.55Z M.75 .45A.28 .28 0 1 0 .75 1.01A.28 .28 0 1 0 .75 .45Z"
    }
  },
  "mixed": [
    "spark",
    "crescent",
    "cometMark",
    "planet",
    "eclipseMark",
    "constellation",
    "star"
  ],
  "descriptions": {
    "sunflower": "Golden angle · a field of little stars",
    "eccentric": "A wandering nebula · modulo five",
    "prime": "Only prime-indexed stars appear",
    "spiral": "Comet marks · a linear spiral",
    "porcelain": "Lunar phases · eight concentric bands",
    "confetti": "A seven-symbol celestial atlas"
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "spark",
    "orientation": "radial",
    "sides": 5,
    "size": 0.9,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "starlight",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "night",
    "guides": "none",
    "annotation": true,
    "duration": 8,
    "title": "The Field of Fallen Stars"
  },
  "presets": {
    "sunflower": {
      "title": "The Field of Fallen Stars",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "spark",
      "orientation": "radial",
      "size": 0.9,
      "sizeMode": "equal",
      "palette": "starlight",
      "colorMode": "radial",
      "paper": "night"
    },
    "eccentric": {
      "title": "The Wandering Nebula",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "planet",
      "orientation": "radial",
      "size": 0.95,
      "palette": "nebula",
      "colorMode": "modulo",
      "modulus": 5,
      "paper": "violet"
    },
    "prime": {
      "title": "The Constellation of Chosen Numbers",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "constellation",
      "orientation": "fixed",
      "size": 1.4,
      "palette": "aurora",
      "colorMode": "radial",
      "paper": "deep"
    },
    "spiral": {
      "title": "The Comet’s Long Goodbye",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "cometMark",
      "orientation": "tangent",
      "size": 1.1,
      "palette": "comet",
      "colorMode": "radial",
      "paper": "deep"
    },
    "porcelain": {
      "title": "The Moon’s Porcelain",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "crescent",
      "orientation": "radial",
      "size": 1.1,
      "palette": "lunar",
      "colorMode": "rings",
      "bands": 8,
      "paper": "night"
    },
    "confetti": {
      "title": "An Atlas of Small Universes",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "atlas",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "observatory"
    }
  }
};
