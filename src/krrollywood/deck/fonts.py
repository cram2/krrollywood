"""
The fonts the PDF renderer embeds, registered with reportlab.
"""

from __future__ import annotations

from dataclasses import dataclass

from reportlab.lib.fonts import addMapping
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from krrollywood.lettering import (
    FontFamily,
    FontFiles,
    FontRole,
    FontVariant,
    Typeface,
)


@dataclass(kw_only=True)
class PDFFonts:
    """
    A typeface's fonts as reportlab knows them: each variant registered under the
    name of its file, and the text fonts' variants mapped to their family, so bold
    and italic markup find them.
    """

    typeface: Typeface
    """
    The typeface whose fonts are registered.
    """

    files: FontFiles
    """
    Where the font files are found.
    """

    def font_name(
        self, *, role: FontRole, variant: FontVariant = FontVariant.REGULAR
    ) -> str:
        """
        :param role: A role.
        :param variant: A variant of the role's font.
        :return: The name paragraphs name the variant by.
        """
        return self.family(role=role).font_name(variant=variant)

    def family(self, *, role: FontRole) -> FontFamily:
        """
        :param role: A role.
        :return: The family whose files set text of that role.
        """
        return self.typeface.font(role=role).family

    def register(self) -> None:
        """
        Register the typeface's font files with reportlab, so paragraphs can name the
        fonts: every variant of the sans-serif and the monospaced font, and the regular
        variant of the symbol font, which symbols are set in whatever their weight.

        :raises MissingFontFile: If a font file is not found.
        """
        families = [
            self.family(role=role) for role in (FontRole.SANS_SERIF, FontRole.MONOSPACE)
        ]
        for family in families:
            for variant in FontVariant:
                self.register_file(family=family, variant=variant)
        self.register_file(
            family=self.family(role=FontRole.SYMBOL), variant=FontVariant.REGULAR
        )
        # reportlab maps every weight of a registered file's name to the file itself,
        # so the families are mapped only once all files are registered: the symbol
        # font may be the sans-serif family's regular file, whose name is the family's.
        for family in families:
            for variant in FontVariant:
                name = family.font_name(variant=variant)
                addMapping(family.file_stem, variant.bold, variant.italic, name)

    def register_file(self, *, family: FontFamily, variant: FontVariant) -> None:
        """
        Register the file of one variant under the name of the file.

        :param family: A font family.
        :param variant: One of its variants.
        :raises MissingFontFile: If the file is not found.
        """
        path = self.files.path(family=family, variant=variant)
        pdfmetrics.registerFont(TTFont(family.font_name(variant=variant), path))
