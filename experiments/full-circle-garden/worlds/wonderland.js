/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["wonderland"] = {
  "id": "wonderland",
  "label": "Down the Rabbit Hole",
  "lang": "en",
  "title": "Down the Rabbit Hole.",
  "subtitle": "A catalogue of perfectly impossible plants",
  "kicker": "FULL CIRCLE / A curious departure",
  "lede": "A rabbit has been here. The roses disagree about their colour, the clocks have forgotten the hour, and the numbers insist that everything is quite logical. Plant a curiosity and see what becomes of it.",
  "composer": "Plant a curiosity.",
  "customTitle": "Curiouser and curiouser",
  "theme": {
    "paper": "#f1e7d5",
    "ink": "#342b35",
    "muted": "#68564d",
    "line": "#d1bda9",
    "accent": "#9d3344",
    "panel": "#fbf3e4"
  },
  "palettes": {
    "roses": [
      "#edd2b4",
      "#c67a76",
      "#b34853",
      "#8e283e",
      "#5c2033"
    ],
    "hatter": [
      "#cc9d47",
      "#59816b",
      "#879dba",
      "#a65e79",
      "#e0b96d"
    ],
    "cards": [
      "#9d3344",
      "#272b37",
      "#e8d7b1",
      "#ba904e"
    ],
    "cheshire": [
      "#e7b1c8",
      "#bb79ad",
      "#8866a3",
      "#67507b",
      "#d28d93"
    ],
    "tea": [
      "#f0d6a4",
      "#c99c77",
      "#a36e55",
      "#76525a",
      "#55596a"
    ],
    "keyhole": [
      "#ead39b",
      "#bc984f",
      "#8f6a38",
      "#d4b878",
      "#f1e1b6"
    ],
    "lookingGlass": [
      "#bac7c7",
      "#7194a4",
      "#65807e",
      "#b9a5c2",
      "#554968"
    ]
  },
  "paletteLabels": {
    "roses": "Painted roses · crimson & cream",
    "hatter": "Hatter’s hat · gold & green",
    "cards": "A pack of cards · ink & red",
    "cheshire": "Cheshire grin · mauve & violet",
    "tea": "Unbirthday tea · amber & rose",
    "keyhole": "The golden key · antique brass",
    "lookingGlass": "Looking-glass · mist & lavender"
  },
  "papers": {
    "vellum": [
      "#f2e5ce",
      "#342b35"
    ],
    "velvet": [
      "#32242d",
      "#f2e1c5"
    ],
    "forest": [
      "#243b35",
      "#f2e1c5"
    ],
    "ink": [
      "#222633",
      "#e9d9bb"
    ],
    "rosePaper": [
      "#eed6d6",
      "#5c2033"
    ]
  },
  "paperLabels": {
    "vellum": "Storybook vellum",
    "velvet": "Crimson velvet",
    "forest": "A very curious forest",
    "ink": "Printer’s ink",
    "rosePaper": "Rose-tinted paper"
  },
  "shapes": {
    "spade": {
      "label": "♠ Spade",
      "path": "M0 -1.2C-.35 -.65 -1.1 -.28 -1.1 .33C-1.1 .93 -.35 1.02 0 .48C.35 1.02 1.1 .93 1.1 .33C1.1 -.28 .35 -.65 0 -1.2Z M-.22 .3L-.48 1.22H.48L.22 .3Z"
    },
    "club": {
      "label": "♣ Club",
      "path": "M0 -1.16A.55 .55 0 1 0 0 -.06A.55 .55 0 1 0 0 -1.16Z M-.61 -.18A.55 .55 0 1 0 -.61 .92A.55 .55 0 1 0 -.61 -.18Z M.61 -.18A.55 .55 0 1 0 .61 .92A.55 .55 0 1 0 .61 -.18Z M-.2 .35L-.45 1.22H.45L.2 .35Z"
    },
    "rabbit": {
      "label": "White rabbit",
      "path": "M-.5 -.35C-1 -1.8 -.42 -1.8 -.16 -.48L.16 -.48C.42 -1.8 1 -1.8 .5 -.35C1.2 .25 .72 1.12 0 1.12S-1.2 .25 -.5 -.35Z"
    },
    "key": {
      "label": "Golden key",
      "path": "M0 -1.35A.57 .57 0 1 0 0 -.21A.57 .57 0 1 0 0 -1.35Z M0 -1.05A.27 .27 0 1 1 0 -.51A.27 .27 0 1 1 0 -1.05Z M-.15 -.25H.15V.45H.58V.72H.15V1.06H.48V1.32H-.15Z"
    },
    "hat": {
      "label": "Hatter’s hat",
      "path": "M-.78 -1.1H.78L.5 .38H1.22V.75Q0 1.12 -1.22 .75V.38H-.5Z"
    },
    "clock": {
      "label": "Pocket watch",
      "path": "M0 -1.12A1 1 0 1 0 0 .88A1 1 0 1 0 0 -1.12Z M0 -.89A.77 .77 0 1 1 0 .65A.77 .77 0 1 1 0 -.89Z M-.08 -.63H.08V-.16L.48 .08L.39 .22L-.08 -.05Z M-.22 -1.28H.22V-1.05H-.22Z"
    },
    "rosebud": {
      "label": "Painted rose",
      "path": "M0 -1.2C.65 -1.42 1.25 -.8 .92 -.29C1.47 .18 1.04 .96 .48 .94C.18 1.43 -.7 1.16 -.76 .69C-1.45 .42 -1.29 -.44 -.76 -.64C-.75 -1.13 -.31 -1.32 0 -1.2Z M0 -.75C-.65 -.77 -.86 -.1 -.32 .16C-.53 .63 .35 .94 .67 .42C1.07 -.17 .5 -.65 0 -.75Z M-.04 -.34C.38 -.47 .64 -.02 .28 .25C-.17 .49 -.45 -.13 -.04 -.34Z"
    }
  },
  "mixed": [
    "heart",
    "diamond",
    "spade",
    "club",
    "rabbit",
    "hat",
    "key"
  ],
  "descriptions": {
    "sunflower": "Golden-angle roses · entirely logical, apparently",
    "eccentric": "A slight deviation · the Cheshire Cat approves",
    "prime": "Only the prime-numbered rabbits are invited",
    "spiral": "A pocket watch in a hurry · linear radius",
    "porcelain": "An unbirthday service · rings of tea",
    "confetti": "Seven impossible guests · modulo seven"
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "rosebud",
    "orientation": "radial",
    "sides": 5,
    "size": 1.05,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "roses",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "vellum",
    "guides": "none",
    "annotation": true,
    "duration": 8,
    "title": "The Queen’s Painted Roses"
  },
  "presets": {
    "sunflower": {
      "title": "The Queen’s Painted Roses",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "rosebud",
      "orientation": "radial",
      "size": 1.05,
      "sizeMode": "equal",
      "palette": "roses",
      "colorMode": "radial",
      "paper": "vellum"
    },
    "eccentric": {
      "title": "The Cheshire Cat’s Grin",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "hat",
      "orientation": "radial",
      "size": 0.95,
      "palette": "cheshire",
      "colorMode": "modulo",
      "modulus": 5,
      "paper": "velvet"
    },
    "prime": {
      "title": "The White Rabbit’s Guest List",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "rabbit",
      "orientation": "fixed",
      "size": 1.3,
      "palette": "keyhole",
      "colorMode": "radial",
      "paper": "forest"
    },
    "spiral": {
      "title": "Late for a Very Important Date",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "clock",
      "orientation": "tangent",
      "size": 1.1,
      "palette": "lookingGlass",
      "colorMode": "radial",
      "paper": "ink"
    },
    "porcelain": {
      "title": "The Unbirthday Tea Party",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "key",
      "orientation": "radial",
      "size": 1.1,
      "palette": "tea",
      "colorMode": "rings",
      "bands": 8,
      "paper": "vellum"
    },
    "confetti": {
      "title": "A Pack of Mathematical Cards",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "cards",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "velvet"
    }
  }
};
