/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["original"] = {
  "id": "original",
  "label": "Original garden",
  "lang": "en",
  "title": "The Garden of Numbers.",
  "kicker": "The geometry of growth",
  "lede": "A seed, an angle, a little room to grow. Compose a garden from mathematical rules and watch its invisible order emerge, spiral by spiral.",
  "composer": "Plant an idea.",
  "customTitle": "A garden of your own",
  "theme": {
    "paper": "#f4f0e5",
    "ink": "#293c32",
    "muted": "#58665b",
    "line": "#d8d7c8",
    "accent": "#a34e36",
    "panel": "#fbf9f1"
  },
  "palettes": {
    "botanical": [
      "#e7c875",
      "#d3ce80",
      "#a1b57d",
      "#6f9f92",
      "#bba3cd"
    ],
    "autumn": [
      "#f4d38a",
      "#db9c51",
      "#c86d49",
      "#a14b42",
      "#d5b29b"
    ],
    "porcelain": [
      "#b8d2df",
      "#729cb6",
      "#456f92",
      "#2c4b72",
      "#152f54"
    ],
    "candy": [
      "#f48fae",
      "#ffd47c",
      "#a9d577",
      "#61c9c0",
      "#89a4e7",
      "#bb92d5",
      "#e8a08a"
    ],
    "ocean": [
      "#d3ebd7",
      "#90c6b5",
      "#479c9e",
      "#6386ba",
      "#b2a0d1"
    ],
    "rose": [
      "#f7d8d0",
      "#e6a9b4",
      "#c77e9c",
      "#994c75",
      "#743d59"
    ],
    "mono": [
      "#eeeeea",
      "#c6c9c8",
      "#9baba8",
      "#687675",
      "#42504e"
    ]
  },
  "papers": {
    "dark": [
      "#1b2925",
      "#efe8d3"
    ],
    "ivory": [
      "#f3eee2",
      "#283b33"
    ],
    "white": [
      "#ffffff",
      "#24382f"
    ],
    "black": [
      "#121416",
      "#f3efdf"
    ],
    "clay": [
      "#352823",
      "#f3e0c6"
    ]
  },
  "presets": {
    "sunflower": {
      "title": "The Sunflower",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "seed",
      "orientation": "radial",
      "size": 1,
      "sizeMode": "equal",
      "palette": "botanical",
      "colorMode": "radial",
      "paper": "dark"
    },
    "eccentric": {
      "title": "The Eccentric Garden",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "diamond",
      "orientation": "radial",
      "size": 0.95,
      "palette": "autumn",
      "colorMode": "modulo",
      "modulus": 5,
      "paper": "clay"
    },
    "prime": {
      "title": "The Prime Garden",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "star",
      "orientation": "fixed",
      "size": 1.35,
      "palette": "ocean",
      "colorMode": "radial",
      "paper": "dark"
    },
    "spiral": {
      "title": "The Spiral Garden",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "dash",
      "orientation": "tangent",
      "size": 1.05,
      "palette": "rose",
      "colorMode": "radial",
      "paper": "black"
    },
    "porcelain": {
      "title": "Blue Porcelain",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "petal",
      "orientation": "radial",
      "size": 1.1,
      "palette": "porcelain",
      "colorMode": "rings",
      "bands": 8,
      "paper": "ivory"
    },
    "confetti": {
      "title": "Modular Confetti",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "candy",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "dark"
    }
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "seed",
    "orientation": "radial",
    "sides": 5,
    "size": 1,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "botanical",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "dark",
    "guides": "none",
    "annotation": true,
    "duration": 8
  },
  "shapes": {},
  "paletteLabels": {
    "botanical": "Botanical · moss & gold",
    "autumn": "Autumn · persimmon & ochre",
    "porcelain": "Porcelain · cobalt & ink",
    "candy": "Confetti · playful brights",
    "ocean": "Tidepool · teal & lavender",
    "rose": "Rose garden · blush & wine",
    "mono": "Graphite · silver & charcoal"
  },
  "paperLabels": {
    "dark": "Midnight garden",
    "ivory": "Ivory",
    "white": "White",
    "black": "Black ink",
    "clay": "Dark clay"
  },
  "descriptions": {
    "sunflower": "Golden angle · radial gradient",
    "eccentric": "Near-golden · repeating colors",
    "prime": "Prime-indexed seeds only",
    "spiral": "Linear radial growth",
    "porcelain": "Geometric petals · pale paper",
    "confetti": "Mixed shapes · modulo seven"
  }
};
