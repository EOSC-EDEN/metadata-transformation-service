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
  <xsl:variable name="properties" select="'creators', 'titles', 'publisher', 'publicationYear', 'types', 'subjects', 'contributors', 'dates', 'relatedIdentifiers', 'descriptions', 'geoLocations'"/>

  <xsl:template name="main">
    <xsl:apply-templates select="json-to-xml($json-text)/fn:map"/>
  </xsl:template>

  <xsl:template match="/fn:map">
    <xsl:for-each select="fn:*[@key = ('prefix', 'suffix', 'url', 'container', 'event')]">
      <xsl:message>Ignored the DataCite REST API field {@key}: it has no place in the XML.</xsl:message>
    </xsl:for-each>
    <xsl:for-each select="distinct-values(.//fn:*[@key = 'valueURI']/@key)">
      <xsl:message>Read InvenioRDM's {.} as {replace(., 'URI$', 'Uri')}, the DataCite JSON name.</xsl:message>
    </xsl:for-each>
    <xsl:if test=".//fn:string[@key = ('pointLongitude', 'pointLatitude', 'westBoundLongitude', 'eastBoundLongitude', 'southBoundLatitude', 'northBoundLatitude')]">
      <xsl:message>Read coordinates written as text (as InvenioRDM does) as numbers.</xsl:message>
    </xsl:if>
    <xsl:variable name="doi" select="string(fn:string[@key = 'doi'])"/>
    <xsl:if test="fn:string[@key = ('prefix', 'suffix')] and lower-case($doi) != lower-case(fn:string[@key = 'prefix'] || '/' || fn:string[@key = 'suffix'])">
      <xsl:message terminate="yes">prefix and suffix don't match doi {$doi}</xsl:message>
    </xsl:if>
    <resource>
      <identifier identifierType="DOI">{$doi}</identifier>
      <xsl:apply-templates select="for $key in $properties return fn:*[@key = $key]"/>
    </resource>
  </xsl:template>

  <!-- An empty list, as InvenioRDM writes ("subjects": []), is no element at all. -->
  <xsl:template match="fn:array[empty(*)]" priority="2"/>

  <!-- JSON keys become attributes of the same name, except lang (xml:lang) and ...Uri (...URI). -->
  <xsl:template match="fn:*" mode="attribute">
    <xsl:attribute name="{if (@key = 'lang') then 'xml:lang' else replace(@key, 'Uri$', 'URI')}" select="string(.)"/>
  </xsl:template>

  <xsl:template match="fn:array[@key = ('creators', 'contributors')]">
    <xsl:variable name="entry" select="replace(@key, 's$', '')"/>
    <xsl:element name="{@key}">
      <xsl:for-each select="fn:map">
        <xsl:element name="{$entry}">
          <xsl:apply-templates select="fn:*[@key = 'contributorType']" mode="attribute"/>
          <xsl:element name="{$entry}Name">
            <xsl:apply-templates select="fn:*[@key = ('nameType', 'lang')]" mode="attribute"/>
            <xsl:value-of select="fn:string[@key = 'name']"/>
          </xsl:element>
          <xsl:apply-templates select="for $key in ('givenName', 'familyName', 'nameIdentifiers', 'affiliation') return fn:*[@key = $key]"/>
        </xsl:element>
      </xsl:for-each>
    </xsl:element>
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

  <xsl:template match="fn:array[@key = 'titles']" priority="1">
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

  <!-- A list whose entries hold their text under the entry's own name, and attributes. -->
  <xsl:template match="fn:array[@key = ('subjects', 'dates', 'relatedIdentifiers')]">
    <xsl:variable name="entry" select="replace(@key, 's$', '')"/>
    <xsl:element name="{@key}">
      <xsl:for-each select="fn:map">
        <xsl:element name="{$entry}">
          <xsl:apply-templates select="fn:*[@key != $entry]" mode="attribute"/>
          <xsl:value-of select="fn:string[@key = $entry]"/>
        </xsl:element>
      </xsl:for-each>
    </xsl:element>
  </xsl:template>

  <!-- A newline in the JSON is a line break (<br/>). -->
  <xsl:template match="fn:array[@key = 'descriptions']">
    <descriptions>
      <xsl:for-each select="fn:map">
        <description>
          <xsl:apply-templates select="fn:*[@key != 'description']" mode="attribute"/>
          <xsl:for-each select="tokenize(fn:string[@key = 'description'], '&#10;')">
            <xsl:if test="position() > 1"><br/></xsl:if>
            <xsl:value-of select="."/>
          </xsl:for-each>
        </description>
      </xsl:for-each>
    </descriptions>
  </xsl:template>

  <xsl:template match="fn:array[@key = 'geoLocations']">
    <geoLocations>
      <xsl:for-each select="fn:map">
        <geoLocation>
          <xsl:apply-templates select="for $key in ('geoLocationPlace', 'geoLocationPoint', 'geoLocationBox', 'geoLocationPolygon') return fn:*[@key = $key]"/>
        </geoLocation>
      </xsl:for-each>
    </geoLocations>
  </xsl:template>

  <xsl:template match="fn:string[@key = 'geoLocationPlace']">
    <geoLocationPlace>{.}</geoLocationPlace>
  </xsl:template>

  <!-- In the order of DataCite's examples; the XSD allows any. -->
  <xsl:template match="fn:map[@key = ('geoLocationPoint', 'geoLocationBox', 'polygonPoint', 'inPolygonPoint')]">
    <xsl:element name="{@key}">
      <xsl:for-each select="for $key in ('pointLatitude', 'pointLongitude', 'westBoundLongitude', 'eastBoundLongitude', 'southBoundLatitude', 'northBoundLatitude') return *[@key = $key]">
        <xsl:element name="{@key}">{normalize-space()}</xsl:element>
      </xsl:for-each>
    </xsl:element>
  </xsl:template>

  <!-- The XSD wants the polygon's inner point last. -->
  <xsl:template match="fn:array[@key = 'geoLocationPolygon']">
    <geoLocationPolygon>
      <xsl:apply-templates select="fn:map/fn:map[@key = 'polygonPoint'], fn:map/fn:map[@key = 'inPolygonPoint']"/>
    </geoLocationPolygon>
  </xsl:template>
</xsl:stylesheet>
