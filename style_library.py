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
            color: str = "", effect: str = "") -> str:
    """Prompt, then shot, colour and effect, then art style and mixing.

    The generator these names come from computes `prompt + art style + mixing`;
    its shot/colour/effect buttons edit the prompt itself, so that is where they
    land here too.
    """
    parts = [prompt.strip()]
    extras = (
        (next((i.suffix for i in SHOT_TYPES if i.name == shot), ""), ),
        (next((i.suffix for i in COLORS if i.name == color), ""), ),
        (next((i.suffix for i in EFFECTS if i.name == effect), ""), ),
    )
    parts.extend(extra[0] for extra in extras if extra[0])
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
