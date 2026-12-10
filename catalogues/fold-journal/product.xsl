<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
<xsl:output method="html" omit-xml-declaration="yes" encoding="UTF-8"/>
<xsl:template match="/product">
<header><span>Material culture</span><a href="../index.html">Fold Journal</a><span>Object studies</span></header>
<main><article><div class="headline"><p><xsl:value-of select="category"/> · <xsl:value-of select="date"/></p><h1><xsl:value-of select="name"/></h1></div>
<div class="columns"><section class="notes"><h2>Object notes</h2><p class="lead"><xsl:value-of select="description"/></p>
<h2>Construction</h2><p><xsl:value-of select="material"/></p></section><figure><xsl:value-of select="hero" disable-output-escaping="yes"/><figcaption><xsl:value-of select="source_title"/> · Cleveland Museum of Art</figcaption></figure>
<aside><h2>Dimensions</h2><dl><xsl:for-each select="width|depth|height"><dt><xsl:value-of select="name()"/></dt><dd><xsl:value-of select="."/> mm</dd></xsl:for-each></dl></aside></div>
<xsl:value-of select="gallery" disable-output-escaping="yes"/></article></main>
<footer><a href="{previous}">← Previous study</a><a href="{next}">Next study →</a></footer>
</xsl:template></xsl:stylesheet>
