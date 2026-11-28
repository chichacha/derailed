/* Parallel Gardens: world configuration. No DOM or rendering logic. */
window.GardenWorlds = window.GardenWorlds || {};
window.GardenWorlds["geometric"] = {
  "id": "geometric",
  "label": "The Geometric Conservatory",
  "lang": "en",
  "title": "The Geometric Conservatory.",
  "subtitle": "Botany for an abstract world",
  "kicker": "FULL CIRCLE / Form follows curiosity",
  "lede": "No soil, no seasons, no botanical qualifications. A circle, a line and a handful of primary colours are all a plant needs here. Grow an arrangement of forms, not flowers.",
  "composer": "Compose a little order.",
  "customTitle": "An arrangement of possibilities",
  "theme": {
    "paper": "#f0ede3",
    "ink": "#22272a",
    "muted": "#555c60",
    "line": "#c4c2b8",
    "accent": "#a92f33",
    "panel": "#faf7ee"
  },
  "palettes": {
    "primary": [
      "#e8b83f",
      "#d64b3c",
      "#345e9f",
      "#272c32",
      "#f0e9d5"
    ],
    "construct": [
      "#b83d36",
      "#dfb4a0",
      "#ded8ca",
      "#33434b",
      "#282c2c"
    ],
    "deStijl": [
      "#c32e35",
      "#e9bd3a",
      "#2657a2",
      "#25282b",
      "#f5efdc"
    ],
    "modern": [
      "#c7774c",
      "#d4ba72",
      "#69857e",
      "#38576a",
      "#2b333a"
    ],
    "blueprint": [
      "#c7d5df",
      "#8eafc7",
      "#4c7da5",
      "#2b547c",
      "#1b3656"
    ],
    "monochrome": [
      "#f4f0df",
      "#c4c2b8",
      "#878b88",
      "#4c5354",
      "#24282b"
    ],
    "kinetic": [
      "#ebc344",
      "#d54b42",
      "#315fa0",
      "#3c8b83",
      "#e9a46a",
      "#b38ab4",
      "#33383a"
    ]
  },
  "paletteLabels": {
    "primary": "Primary studies · red, yellow & blue",
    "construct": "Constructivist · brick & ink",
    "deStijl": "De Stijl inspired · primary blocks",
    "modern": "Modernist earth · clay & teal",
    "blueprint": "Blueprint · architectural blues",
    "monochrome": "Form without colour",
    "kinetic": "Kinetic colour · seven pigments"
  },
  "papers": {
    "museum": [
      "#f2eee2",
      "#262a2e"
    ],
    "blackboard": [
      "#24282d",
      "#f2eee2"
    ],
    "blueprintPaper": [
      "#1b3656",
      "#d9e5ef"
    ],
    "concrete": [
      "#c9c9c2",
      "#292d31"
    ],
    "warmWhite": [
      "#fff9e9",
      "#292d31"
    ]
  },
  "paperLabels": {
    "museum": "Museum paper",
    "blackboard": "Black studio",
    "blueprintPaper": "Architect’s blue",
    "concrete": "Concrete",
    "warmWhite": "Warm white"
  },
  "shapes": {
    "semicircle": {
      "label": "Semicircle",
      "path": "M-1 0A1 1 0 0 1 1 0Z"
    },
    "quarter": {
      "label": "Quarter circle",
      "path": "M0 0V-1.15A1.15 1.15 0 0 1 1.15 0Z"
    },
    "cross": {
      "label": "Cross",
      "path": "M-.34 -1.12H.34V-.34H1.12V.34H.34V1.12H-.34V.34H-1.12V-.34H-.34Z"
    },
    "chevron": {
      "label": "Chevron",
      "path": "M-1 -.88L0 -.1 1 -.88V-.14L0 .9 -1 -.14Z"
    },
    "arch": {
      "label": "Architectural arch",
      "path": "M-1 1V-.1A1 1 0 0 1 1 -.1V1H.54V-.1A.54 .54 0 0 0 -.54 -.1V1Z"
    },
    "split": {
      "label": "Split disc",
      "path": "M-.1 -1A1 1 0 0 0 -.1 1Z M.1 -1A1 1 0 0 1 .1 1Z"
    },
    "trapezoid": {
      "label": "Trapezoid",
      "path": "M-.58 -.9H.58L1.12 .9H-1.12Z"
    }
  },
  "mixed": [
    "circle",
    "triangle",
    "square",
    "semicircle",
    "quarter",
    "cross",
    "arch"
  ],
  "descriptions": {
    "sunflower": "Golden-angle geometry · primary colours",
    "eccentric": "A slight angular deviation · repeating primary blocks",
    "prime": "Prime-indexed architectural arches",
    "spiral": "Linear growth · directional chevrons",
    "porcelain": "Eight concentric colour bands · quarter circles",
    "confetti": "Seven basic forms · modular composition"
  },
  "defaults": {
    "angle": 137.50776405003785,
    "count": 900,
    "power": 0.5,
    "filter": "all",
    "filterMod": 5,
    "filterRem": 0,
    "shape": "semicircle",
    "orientation": "radial",
    "sides": 5,
    "size": 0.95,
    "sizeMode": "equal",
    "opacity": 95,
    "palette": "primary",
    "colorMode": "radial",
    "modulus": 5,
    "bands": 6,
    "reverse": false,
    "paper": "museum",
    "guides": "none",
    "annotation": true,
    "duration": 8,
    "title": "The Primary Arrangement"
  },
  "presets": {
    "sunflower": {
      "title": "The Primary Arrangement",
      "angle": 137.50776405003785,
      "count": 900,
      "power": 0.5,
      "shape": "semicircle",
      "orientation": "radial",
      "size": 0.95,
      "sizeMode": "equal",
      "palette": "primary",
      "colorMode": "radial",
      "paper": "museum"
    },
    "eccentric": {
      "title": "A Small Rebellion of Angles",
      "angle": 138.2,
      "count": 850,
      "power": 0.5,
      "shape": "trapezoid",
      "orientation": "radial",
      "size": 0.95,
      "palette": "deStijl",
      "colorMode": "modulo",
      "modulus": 3,
      "paper": "warmWhite"
    },
    "prime": {
      "title": "The Indivisible Pavilion",
      "angle": 137.50776405003785,
      "count": 1500,
      "power": 0.5,
      "filter": "prime",
      "shape": "arch",
      "orientation": "fixed",
      "size": 1.45,
      "palette": "blueprint",
      "colorMode": "radial",
      "paper": "blueprintPaper",
      "reverse": true
    },
    "spiral": {
      "title": "The Kinetic Staircase",
      "angle": 137.1,
      "count": 650,
      "power": 1,
      "shape": "chevron",
      "orientation": "tangent",
      "size": 1.05,
      "palette": "modern",
      "colorMode": "radial",
      "paper": "blackboard"
    },
    "porcelain": {
      "title": "Studies in a Quarter Circle",
      "angle": 137.50776405003785,
      "count": 700,
      "power": 0.5,
      "shape": "quarter",
      "orientation": "radial",
      "size": 1.1,
      "palette": "monochrome",
      "colorMode": "rings",
      "bands": 8,
      "paper": "concrete"
    },
    "confetti": {
      "title": "A Symposium of Shapes",
      "angle": 137.5,
      "count": 850,
      "power": 0.5,
      "shape": "mixed",
      "orientation": "twist",
      "size": 0.9,
      "palette": "kinetic",
      "colorMode": "modulo",
      "modulus": 7,
      "paper": "museum"
    }
  }
};
