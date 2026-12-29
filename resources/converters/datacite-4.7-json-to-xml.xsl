<?xml version="1.0" encoding="UTF-8"?>
<!--
  DataCite's own JSON (the "attributes" of the DataCite REST API, as InvenioRDM exports them) to
  DataCite 4.7 XML. The JSON Schema has already checked the record, so every key here is known.
  Fields that only exist in the REST API are ignored, each with a warning.
-->
<xsl:stylesheet version="3.0" expand-text="yes"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:fn="http://www.w3.org/2005/xpath-functions"
    xmlns="http://datacite.org/schema/kernel-4"
    exclude-result-prefixes="#all">
  <xsl:output method="xml" indent="yes"/>
  <xsl:param name="json-text"/>

  <!-- The order of the properties in the XML; the XSD allows any. -->
  <xsl:variable name="properties" select="'creators', 'titles', 'publisher', 'publicationYear', 'types'"/>

  <xsl:template name="main">
    <xsl:apply-templates select="json-to-xml($json-text)/fn:map"/>
  </xsl:template>

  <xsl:template match="/fn:map">
    <xsl:for-each select="fn:*[@key = ('prefix', 'suffix', 'url', 'container', 'event')]">
      <xsl:message>Ignored the DataCite REST API field {@key}: it has no place in the XML.</xsl:message>
    </xsl:for-each>
    <xsl:variable name="doi" select="string(fn:string[@key = 'doi'])"/>
    <xsl:if test="fn:string[@key = ('prefix', 'suffix')] and lower-case($doi) != lower-case(fn:string[@key = 'prefix'] || '/' || fn:string[@key = 'suffix'])">
      <xsl:message terminate="yes">prefix and suffix don't match doi {$doi}</xsl:message>
    </xsl:if>
    <resource>
      <identifier identifierType="DOI">{$doi}</identifier>
      <xsl:apply-templates select="for $key in $properties return fn:*[@key = $key]"/>
    </resource>
  </xsl:template>

  <!-- JSON keys become attributes of the same name, except lang (xml:lang) and ...Uri (...URI). -->
  <xsl:template match="fn:*" mode="attribute">
    <xsl:attribute name="{if (@key = 'lang') then 'xml:lang' else replace(@key, 'Uri$', 'URI')}" select="string(.)"/>
  </xsl:template>

  <xsl:template match="fn:array[@key = 'creators']">
    <creators>
      <xsl:for-each select="fn:map">
        <creator>
          <creatorName>
            <xsl:apply-templates select="fn:*[@key = ('nameType', 'lang')]" mode="attribute"/>
            <xsl:value-of select="fn:string[@key = 'name']"/>
          </creatorName>
          <xsl:apply-templates select="for $key in ('givenName', 'familyName', 'nameIdentifiers', 'affiliation') return fn:*[@key = $key]"/>
        </creator>
      </xsl:for-each>
    </creators>
  </xsl:template>

  <xsl:template match="fn:string[@key = ('givenName', 'familyName')]">
    <xsl:element name="{@key}">{.}</xsl:element>
  </xsl:template>

  <xsl:template match="fn:array[@key = 'nameIdentifiers']">
    <xsl:for-each select="fn:map">
      <nameIdentifier>
        <xsl:apply-templates select="fn:*[@key != 'nameIdentifier']" mode="attribute"/>
        <xsl:value-of select="fn:string[@key = 'nameIdentifier']"/>
      </nameIdentifier>
    </xsl:for-each>
  </xsl:template>

  <xsl:template match="fn:array[@key = 'affiliation']">
    <xsl:for-each select="fn:map">
      <affiliation>
        <xsl:apply-templates select="fn:*[@key != 'name']" mode="attribute"/>
        <xsl:value-of select="fn:string[@key = 'name']"/>
      </affiliation>
    </xsl:for-each>
  </xsl:template>

  <xsl:template match="fn:array[@key = 'titles']">
    <titles>
      <xsl:for-each select="fn:map">
        <title>
          <xsl:apply-templates select="fn:*[@key != 'title']" mode="attribute"/>
          <xsl:value-of select="fn:string[@key = 'title']"/>
        </title>
      </xsl:for-each>
    </titles>
  </xsl:template>

  <xsl:template match="fn:map[@key = 'publisher']">
    <publisher>
      <xsl:apply-templates select="fn:*[@key != 'name']" mode="attribute"/>
      <xsl:value-of select="fn:string[@key = 'name']"/>
    </publisher>
  </xsl:template>

  <xsl:template match="fn:string[@key = 'publicationYear']">
    <publicationYear>{normalize-space()}</publicationYear>
  </xsl:template>

  <xsl:template match="fn:map[@key = 'types']">
    <resourceType>
      <xsl:apply-templates select="fn:*[@key = 'resourceTypeGeneral']" mode="attribute"/>
      <xsl:value-of select="fn:string[@key = 'resourceType']"/>
    </resourceType>
  </xsl:template>
</xsl:stylesheet>
