"""Local prompt-style library for Image Studio.

The names are the ones the user actually browses on Perchance's image generator,
so the vocabulary he already knows transfers directly. The prompt fragments are
TTV's own: Perchance's exact style text is not public, and guessing it would be
worse than writing honest equivalents.

Everything here appends to the positive prompt. Nothing downloads, nothing
uploads, and no style is applied unless it is chosen.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    name: str
    suffix: str
    tags: tuple[str, ...] = ()

    def keys(self) -> tuple[str, ...]:
        """Words that mean this fragment is already in the prompt."""
        if self.tags:
            return self.tags
        words = [word for word in __import__("re").split(r"[^a-z0-9]+", self.name.lower()) if len(word) > 3]
        return tuple(words) or (self.name.lower(),)


def already_present(prompt: str, item: Style) -> bool:
    """True when the prompt already carries this look's own vocabulary.

    Matching is word-boundary aware: a plain substring test would see "light"
    inside "highlights" and silently drop a fragment the user actually asked for.
    """
    import re
    text = prompt.lower()
    return any(re.search(rf"\b{re.escape(key.lower())}\b", text) for key in item.keys())


def _s(name: str, suffix: str, *tags: str) -> Style:
    return Style(name, suffix, tags)


# Art styles, in the order Perchance lists them.
ART_STYLES: tuple[Style, ...] = (
    _s("Painted Anime Plus", "anime painting, painterly brushwork, rich colour, detailed illustration", "anime"),
    _s("Painted Anime", "painted anime style, soft brush strokes, illustration", "anime"),
    _s("Casual Photo", "casual amateur photograph, natural light, candid framing", "photo"),
    _s("Cinematic", "cinematic photograph, anamorphic lens, dramatic lighting, film still", "photo"),
    _s("Digital Painting", "digital painting, detailed brushwork, concept illustration", "paint"),
    _s("Realistic images", "highly realistic, accurate detail, natural colours", "photo"),
    _s("Realistic humans", "photorealistic human subject, natural skin texture, accurate anatomy", "photo"),
    _s("No style", "", "none"),
    _s("Anti-NSFW", "clean safe-for-work content, modest depiction", "safe"),
    _s("League of Legends", "League of Legends splash art style, stylised fantasy game illustration", "game"),
    _s("Concept Art", "professional concept art, design exploration, matte painting", "paint"),
    _s("3D Disney Character", "3D animated character, Disney-style rendering, expressive", "3d"),
    _s("2D Disney Character", "2D animated character, classic Disney-style linework", "2d"),
    _s("Disney Sketch", "Disney-style character sketch, confident pencil linework", "sketch"),
    _s("Concept Sketch", "loose concept sketch, pencil and marker, design thumbnail", "sketch"),
    _s("Painterly", "painterly rendering, visible brush strokes, artistic", "paint"),
    _s("Oil Painting", "oil painting, thick impasto brushwork, canvas texture", "paint"),
    _s("Oil Painting - Realism", "realistic oil painting, fine glazing, classical technique", "paint"),
    _s("Oil Painting - Old", "aged oil painting, darkened varnish, museum antique", "paint"),
    _s("Professional Photo", "professional studio photograph, controlled lighting, sharp focus", "photo"),
    _s("Anime", "anime illustration, clean linework, cel shading", "anime"),
    _s("Drawn Anime", "hand-drawn anime, sketch lines, manga illustration", "anime"),
    _s("Cute Anime", "cute anime style, soft colours, adorable expression", "anime"),
    _s("Soft Anime", "soft-shaded anime, pastel palette, gentle lighting", "anime"),
    _s("Mix Anime", "mixed-media anime illustration, hybrid rendering", "anime"),
    _s("Fantasy Painting", "fantasy illustration, epic scale, painterly detail", "fantasy"),
    _s("Fantasy Landscape", "fantasy landscape, sweeping vista, atmospheric depth", "fantasy"),
    _s("Fantasy Portrait", "fantasy character portrait, ornate detail, dramatic light", "fantasy"),
    _s("Studio Ghibli", "Studio Ghibli-inspired animation still, hand-painted backgrounds", "anime"),
    _s("50s Enamel Sign", "1950s enamel advertising sign, chipped paint, midcentury typography", "retro"),
    _s("Vintage Comic", "vintage comic book art, halftone dots, newsprint texture", "comic"),
    _s("Franco-Belgian Comic", "Franco-Belgian bande dessinée style, clean ligne claire", "comic"),
    _s("Tintin Comic", "Tintin-style ligne claire comic illustration, flat colour", "comic"),
    _s("90s Comic", "1990s comic book art, heavy inks, dynamic shading", "comic"),
    _s("90s Superhero", "1990s superhero comic, exaggerated musculature, cross-hatching", "comic"),
    _s("Medieval", "medieval manuscript illumination, gold leaf, flat perspective", "historical"),
    _s("Pixel Art", "pixel art, limited palette, crisp sprite detail", "pixel"),
    _s("Cute Figurine", "cute vinyl figurine, glossy toy finish, studio product shot", "3d"),
    _s("3D Emoji", "3D emoji render, glossy plastic, bright studio lighting", "3d"),
    _s("Illustration", "clean digital illustration, balanced composition", "paint"),
    _s("Flat Illustration", "flat vector illustration, geometric shapes, limited palette", "vector"),
    _s("Watercolor", "watercolour painting, soft washes, paper bleed", "paint"),
    _s("1990s Photo", "1990s snapshot photograph, film grain, slight colour shift", "retro"),
    _s("1980s Photo", "1980s photograph, warm faded colour, soft focus", "retro"),
    _s("1970s Photo", "1970s photograph, faded earth tones, film grain", "retro"),
    _s("1960s Photo", "1960s photograph, Kodachrome colour, period styling", "retro"),
    _s("1950s Photo", "1950s photograph, black-and-white contrast, period styling", "retro"),
    _s("1940s Photo", "1940s photograph, silver gelatin, wartime era styling", "retro"),
    _s("1930s Photo", "1930s photograph, grainy monochrome, dust bowl era", "retro"),
    _s("1920s Photo", "1920s photograph, sepia tone, soft vignette", "retro"),
    _s("Vintage Pulp Art", "vintage pulp magazine cover art, bold colour, dramatic pose", "retro"),
    _s("50s Infomercial Anime", "1950s advertising anime style, flat retro colour", "retro"),
    _s("3D Pokemon", "3D rendered creature in Pokémon style, bright cartoon shading", "3d"),
    _s("Painted Pokemon", "painted creature in Pokémon illustration style", "paint"),
    _s("2D Pokemon", "2D creature illustration in Pokémon art style, clean outlines", "2d"),
    _s("Vintage Anime", "vintage anime cel, aged film tone, retro shading", "anime"),
    _s("Neon Vintage Anime", "vintage anime with neon colour grading, retro futurism", "anime"),
    _s("Manga", "black-and-white manga panel, screentone shading, ink lines", "anime"),
    _s("Fantasy World Map", "hand-drawn fantasy world map, parchment, cartographic detail", "map"),
    _s("Fantasy City Map", "fantasy city map, illustrated streets, parchment", "map"),
    _s("Old World Map", "antique world map, engraved coastlines, sepia parchment", "map"),
    _s("3D Isometric Icon", "3D isometric icon, soft shadows, clean geometry", "3d"),
    _s("Flat Style Icon", "flat icon design, bold shapes, minimal detail", "vector"),
    _s("Flat Style Logo", "flat vector logo mark, bold geometry, negative space", "vector"),
    _s("Game Art Icon", "game asset icon, painted shading, readable silhouette", "game"),
    _s("Digital Painting Icon", "digital painted icon, rich shading, ornamental", "paint"),
    _s("Concept Art Icon", "concept-art icon, sketch-adjacent, textured", "paint"),
    _s("Cute 3D Icon", "cute 3D icon, rounded forms, soft studio light", "3d"),
    _s("Cute 3D Icon Set", "matching cute 3D icon set, consistent lighting", "3d"),
    _s("Crayon Drawing", "crayon drawing, waxy texture, childlike linework", "sketch"),
    _s("Pencil", "graphite pencil drawing, cross-hatching, paper tooth", "sketch"),
    _s("Tattoo Design", "tattoo flash design, bold outlines, limited palette", "design"),
    _s("Waifu", "anime character portrait, appealing stylised features", "anime"),
    _s("YuGiOh Art", "Yu-Gi-Oh card illustration style, dramatic monster art", "game"),
    _s("Traditional Japanese", "traditional Japanese painting, sumi ink, flat colour", "paint"),
    _s("Nihonga Painting", "Nihonga painting, mineral pigments, gold ground", "paint"),
    _s("Claymation", "claymation still, plasticine texture, stop-motion lighting", "3d"),
    _s("Furry - Painted", "anthropomorphic character, painted illustration", "character"),
    _s("Furry - Drawn", "anthropomorphic character, drawn linework", "character"),
    _s("Furry - Cinematic", "anthropomorphic character, cinematic render, film lighting", "character"),
    _s("Cartoon", "cartoon illustration, bold outlines, expressive shapes", "cartoon"),
    _s("Cursed Photo", "unsettling cursed photograph, wrong lighting, uncanny detail", "photo"),
    _s("MTG Card", "Magic: The Gathering card art, painterly fantasy illustration", "game"),
    _s("Jester", "jester character, motley costume, theatrical pose", "character"),
    _s("Ninja", "ninja character, dark cloth, stealth pose", "character"),
    _s("Random Girl 1", "young woman character portrait, casual styling", "character"),
    _s("Random Girl 2", "young woman character portrait, alternative styling", "character"),
    _s("Lego", "LEGO brick construction, plastic studs, toy photography", "3d"),
    _s("Skittles", "candy-coloured rainbow palette, glossy sugar texture", "abstract"),
    _s("Webcore", "early-web aesthetic, low-res graphics, dithering", "retro"),
    _s("Terraria", "Terraria-style pixel sprite art, tile-based world", "pixel"),
    _s("Final Fantasy", "Final Fantasy concept art, ornate costume detail, fantasy realism", "game"),
    _s("Star Wars Character", "Star Wars-style character design, worn tech, galaxy aesthetic", "character"),
    _s("Star Wars Battle", "Star Wars-style battle scene, laser fire, dramatic scale", "character"),
    _s("Dragonball", "Dragon Ball anime style, spiky energy, dynamic action lines", "anime"),
    _s("Undertale", "Undertale-style pixel art, simple bold shapes", "pixel"),
    _s("ENA", "surreal dreamlike illustration, abstract shapes", "abstract"),
    _s("Neko (Catgirl)", "cat-eared anime character, playful pose", "anime"),
    _s("American Girl", "wholesome American Girl-style doll illustration", "character"),
    _s("NSFW - Realistic", "realistic adult figure study, tasteful lighting", "nsfw"),
    _s("NSFW - Anime", "adult anime illustration, figure study", "nsfw"),
    _s("NSFW - Realistic (Stronger)", "realistic adult figure study, explicit framing, studio light", "nsfw"),
    _s("NSFW - Anime (Stronger)", "adult anime illustration, explicit framing", "nsfw"),
    _s("NSFW Painted Anime", "adult painted anime illustration, figure study", "nsfw"),
    _s("Realistic Human Generator", "photorealistic human portrait, natural skin, studio lighting", "photo"),
)

# Mixing behaves exactly like an additional style appended after the first.
MIX_STYLES: tuple[Style, ...] = (Style("Not Mix", "", ("none",)),) + ART_STYLES

SHOT_TYPES: tuple[Style, ...] = (
    _s("extreme close-up", "extreme close-up shot, fills the frame, intimate detail"),
    _s("low-angle", "low-angle shot, upward perspective, imposing"),
    _s("high-angle", "high-angle shot, downward perspective, overview"),
    _s("aerial", "aerial shot, high vantage, wide expanse"),
    _s("close-up", "close-up shot, subject dominates the frame"),
    _s("portrait", "portrait shot, head and shoulders framing"),
    _s("macro", "macro shot, extreme magnification, fine texture"),
    _s("wide-angle", "wide-angle shot, deep perspective, expansive"),
    _s("establishing", "establishing shot, sets the scene, wide context"),
    _s("over-the-shoulder", "over-the-shoulder shot, foreground shoulder, subject beyond"),
    _s("telephoto", "telephoto shot, compressed perspective, shallow depth"),
    _s("handheld", "handheld shot, slight motion, immediate feel"),
    _s("panoramic", "panoramic shot, sweeping horizontal frame"),
    _s("dramatic", "dramatic composition, strong contrast, theatrical framing"),
)

COLORS: tuple[Style, ...] = (
    _s("vibrant", "vibrant saturated colour palette"),
    _s("warm", "warm colour grade, amber and orange tones"),
    _s("cool", "cool colour grade, blue and teal tones"),
    _s("pastel", "pastel palette, soft light tints"),
    _s("bright", "bright high-key lighting, luminous colour"),
    _s("muted", "muted desaturated palette, subdued tones"),
    _s("neon", "neon colour palette, glowing accents, dark ground"),
    _s("duotone", "two-colour duotone treatment"),
    _s("monochrome", "monochrome palette, single-hue gradation"),
    _s("sterile", "clinical sterile palette, cold white and pale blue"),
)

EFFECTS: tuple[Style, ...] = (
    _s("bokeh", "bokeh background, shallow depth of field, soft circles of light"),
    _s("tilt-shift", "tilt-shift miniature effect, narrow focus band"),
    _s("soft focus", "soft focus, gentle diffusion, dreamy edge"),
    _s("background blur", "blurred background, subject isolation"),
    _s("chromatic aberrations", "chromatic aberration, colour fringing at the edges"),
    _s("light leaks", "film light leaks, orange flare across the frame"),
    _s("rear projection", "rear projection look, projected backdrop, vintage film composite"),
    _s("lens flare", "lens flare, bright anamorphic streak"),
    _s("long exposure", "long exposure, motion trails, silky time blur"),
    _s("golden hour", "golden hour light, low warm sun, long shadows"),
    _s("silhouette", "silhouetted subject against a bright background"),
)

# --- Photographic vocabulary ------------------------------------------------
# These are the dials that make a prompt read as a photograph rather than an
# illustration: which camera, which film, what light, what kind of picture.
# Fragments are written to steer SD 1.5, which responds to concrete camera and
# film language far better than to adjectives like "photorealistic".
PHOTO_STYLES: tuple[Style, ...] = (
    _s("Candid snapshot", "candid snapshot, unposed, caught mid-moment, imperfect framing"),
    _s("Documentary reportage", "documentary reportage photograph, available light, truthful colour"),
    _s("Editorial fashion", "editorial fashion photograph, styled, controlled light, magazine spread"),
    _s("Tabloid paparazzi", "paparazzi photograph, long lens, on-camera flash, caught off guard"),
    _s("Family album", "family album photograph, 1990s colour print, slightly faded, flash indoors"),
    _s("Wedding candid", "wedding candid, warm indoor light, soft background blur"),
    _s("Passport photo", "passport photograph, flat frontal light, plain background, deadpan expression"),
    _s("Yearbook portrait", "school yearbook portrait, blue gradient backdrop, even studio light"),
    _s("Crime scene documentation", "crime scene documentation photograph, wide flash-lit frame, evidence markers"),
    _s("Real estate interior", "real estate listing photograph, wide angle, bright bounced flash, tidy room"),
    _s("Product catalogue", "product catalogue photograph, seamless white background, even lighting"),
    _s("Food photography", "food photograph, side window light, shallow depth, styled plate"),
    _s("Sports action", "sports action photograph, fast shutter, frozen motion, long lens"),
    _s("Concert photography", "concert photograph, stage haze, saturated lights, high ISO grain"),
    _s("Film still", "film still, cinematic framing, motivated lighting, 35mm grain"),
    _s("Nightlife flash photo", "nightclub flash photograph, hard direct flash, deep black background"),
    _s("Souvenir roadside photo", "roadside souvenir photograph, squinting into sun, casual stance, overexposed sky"),
    _s("Security still", "security camera still, fixed high angle, visible video compression"),
    _s("Surveillance still", "surveillance still, monochrome sensor, heavy grain, fixed frame"),
    _s("Mugshot", "booking photograph, flat frontal flash, height chart background"),
    _s("Polaroid keepsake", "instant keepsake photograph, soft contrast, chemical edge bleed"),
    _s("Newspaper photo", "newspaper press photograph, half-tone print texture, black and white"),
    _s("Music video still", "music video still, stylised colour grade, wide anamorphic frame"),
    _s("Magazine cover", "magazine cover photograph, subject centred, headline-negative space at top"),
)

CAMERAS: tuple[Style, ...] = (
    _s("90s Kodak disposable", "photo taken on an old 90s Kodak disposable camera, fixed wide lens, harsh on-camera flash, no edit"),
    _s("Polaroid SX-70", "instant photograph from a Polaroid SX-70, soft low contrast, slight chemical bloom"),
    _s("Canon AE-1 35mm", "shot on a Canon AE-1 with a 50mm f1.8, 35mm film, natural grain"),
    _s("Contax T2", "shot on a Contax T2 compact, 38mm Zeiss lens, fine grain, sharp centre"),
    _s("Hasselblad 500CM", "medium format Hasselblad 500CM, 80mm planar, deep tonal range"),
    _s("Mamiya RZ67", "shot on a Mamiya RZ67 with 110mm lens, medium format, shallow focus"),
    _s("2000s digital compact", "early 2000s digital point-and-shoot, small sensor, visible noise, slight overexposure"),
    _s("Phone front camera", "photograph from a phone front camera, wide selfie distortion, screen grain"),
    _s("CCTV camera", "CCTV security camera frame, wide angle, low bitrate, timestamp overlay"),
    _s("Police evidence camera", "police evidence photograph, uniform flash, flat colour, wide room view"),
    _s("Dashcam", "dashcam frame, windshield reflections, wide lens, daylight exposure"),
    _s("Doorbell camera", "doorbell camera fisheye view, night infrared, harsh contrast"),
    _s("GoPro", "GoPro action camera, ultra wide fisheye, high contrast, motion"),
    _s("Underwater disposable", "underwater disposable camera, blue cast, edge vignette"),
    _s("110 pocket film", "110 film pocket camera, soft lens, heavy grain, vignetting"),
    _s("Super 8 still", "super 8 film still, warm cast, visible grain and gate weave"),
    _s("4x5 large format", "4x5 large format sheet film, extreme detail, selective plane of focus"),
    _s("Press flash bulb", "press camera with flash bulb, 1950s, black and white, hard falloff"),
)

FILM_STOCKS: tuple[Style, ...] = (
    _s("Kodak Portra 400", "Kodak Portra 400, warm skin tones, soft highlight rolloff"),
    _s("Kodak Gold 200", "Kodak Gold 200, amber cast, consumer colour film"),
    _s("Kodak Ektar 100", "Kodak Ektar 100, saturated fine grain, vivid colour"),
    _s("Fuji Superia 400", "Fuji Superia 400, green-cyan cast, punchy contrast"),
    _s("CineStill 800T", "CineStill 800T, tungsten balance, red halation around highlights"),
    _s("Ilford HP5", "Ilford HP5 Plus, black and white, visible grain, wide latitude"),
    _s("Tri-X 400", "Kodak Tri-X 400, gritty monochrome grain, documentary contrast"),
    _s("Expired film", "expired colour film, colour shift, mottled grain, unpredictable casts"),
    _s("Cross-processed", "cross-processed slide film, crushed shadows, acid colour shift"),
    _s("Kodachrome 64", "Kodachrome 64 slide film, dense reds, fine grain, 1970s colour"),
    _s("Provia 100F", "Fujifilm Provia 100F slide film, clean saturated colour"),
    _s("Instax", "Instax instant film, low contrast, cool pastel cast"),
    _s("Agfa Vista", "Agfa Vista 200, eccentric colour, soft grain"),
)

LIGHTING: tuple[Style, ...] = (
    _s("Direct on-camera flash", "direct on-camera flash, hard shadows behind subject, dark falloff"),
    _s("Bounced flash", "bounced flash off a ceiling, even fill, soft shadow under chin"),
    _s("Harsh midday sun", "harsh overhead midday sun, deep eye sockets, burnt highlights"),
    _s("Golden hour backlight", "low golden hour backlight, rim light through hair, warm haze"),
    _s("Blue hour", "blue hour twilight, even ambient light, cooling tones"),
    _s("Overcast diffuse", "flat overcast daylight, no hard shadows, muted colour"),
    _s("Tungsten practicals", "tungsten practical lamps, warm pools of light, dark corners"),
    _s("Candlelight", "candlelight only, warm flickering falloff, deep shadow"),
    _s("Neon signage", "neon signage light, coloured spill on skin, night street"),
    _s("Sodium streetlight", "sodium streetlight, orange cast, hard top light, night"),
    _s("Moonlight", "moonlight only, cold blue key, silver highlights"),
    _s("Studio softbox", "large studio softbox, soft directional key, gentle fill"),
    _s("Ring light", "ring light illumination, circular catchlights, flat even skin"),
    _s("Hard single spot", "single hard spot from above, theatrical shadow, black surround"),
    _s("Window light", "side window light, soft gradient across the face, indoor ambient"),
    _s("Mixed colour temperature", "mixed colour temperature, tungsten interior against daylight window"),
)

ALL_STYLES: tuple[Style, ...] = PHOTO_STYLES + ART_STYLES


def photo_style(name: str) -> Style | None:
    return next((item for item in PHOTO_STYLES if item.name == name), None)


def camera(name: str) -> Style | None:
    return next((item for item in CAMERAS if item.name == name), None)


def film_stock(name: str) -> Style | None:
    return next((item for item in FILM_STOCKS if item.name == name), None)


def lighting(name: str) -> Style | None:
    return next((item for item in LIGHTING if item.name == name), None)


SHAPES: tuple[tuple[str, int, int], ...] = (
    ("Portrait 512x768", 512, 768),
    ("Landscape 768x512", 768, 512),
    ("Square 512x512", 512, 512),
)


def style(name: str) -> Style | None:
    return next((item for item in ART_STYLES if item.name == name), None)


def mix_style(name: str) -> Style | None:
    return next((item for item in MIX_STYLES if item.name == name), None)


def compose(prompt: str, style_name: str = "", mix_name: str = "", shot: str = "",
            color: str = "", effect: str = "", photo_style_name: str = "",
            camera_name: str = "", film_name: str = "", light_name: str = "") -> str:
    """Prompt, then shot, colour, effect, photographic dials, style and mixing.

    The generator these names come from computes `prompt + art style + mixing`;
    its shot/colour/effect buttons edit the prompt itself, so that is where they
    land here too. The photographic dials sit just before the art style, so a
    chosen style still has the last word on the look.
    """
    parts = [prompt.strip()]
    chosen = (
        next((i for i in SHOT_TYPES if i.name == shot), None),
        next((i for i in COLORS if i.name == color), None),
        next((i for i in EFFECTS if i.name == effect), None),
        next((i for i in CAMERAS if i.name == camera_name), None),
        next((i for i in FILM_STOCKS if i.name == film_name), None),
        next((i for i in LIGHTING if i.name == light_name), None),
        next((i for i in PHOTO_STYLES if i.name == photo_style_name), None),
    )
    for item in chosen:
        if item is None or not item.suffix:
            continue
        if already_present(prompt, item) or already_present(" ".join(parts), item):
            continue
        parts.append(item.suffix)
    for name, lookup in ((style_name, style), (mix_name, mix_style)):
        found = lookup(name) if name else None
        if found and found.suffix:
            parts.append(found.suffix)
    return ", ".join(part for part in parts if part)


def shape(name: str) -> tuple[int, int] | None:
    for label, width, height in SHAPES:
        if label == name:
            return width, height
    return None


def summary() -> str:
    lines = [f"{len(ART_STYLES)} art styles, {len(MIX_STYLES) - 1} mixable, {len(SHAPES)} shapes", ""]
    for item in ART_STYLES:
        lines.append(f"  {item.name:<32} {item.suffix[:60]}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(summary())
