<?xml version="1.0" encoding="UTF-8"?>
<!--
  DataCite 4.7 XML to DataCite's own JSON: the "attributes" of the DataCite REST API, as InvenioRDM
  exports them. A key exists exactly when its XML element or attribute exists, so the JSON goes back to
  the same XML. XML that this JSON can't hold stops the conversion with a message naming it.
-->
<xsl:stylesheet version="3.0" expand-text="yes"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:fn="http://www.w3.org/2005/xpath-functions"
    xmlns:d="http://datacite.org/schema/kernel-4"
    xmlns:mts="urn:mts"
    exclude-result-prefixes="#all">
  <xsl:output method="json" indent="yes"/>
  <xsl:strip-space elements="*"/>
  <xsl:preserve-space elements="d:description"/>

  <xsl:template match="/d:resource">
    <xsl:variable name="json" as="element(fn:map)">
      <fn:map>
        <xsl:apply-templates select="*"/>
        <fn:string key="schemaVersion">http://datacite.org/schema/kernel-4</fn:string>
      </fn:map>
    </xsl:variable>
    <xsl:sequence select="parse-json(xml-to-json($json))"/>
  </xsl:template>

  <!-- Anything without a template of its own has no place in the JSON. -->
  <xsl:template match="* | @*" mode="#all" priority="-1">
    <xsl:message terminate="yes">Not supported in DataCite 4.7 JSON: {mts:path(.)}</xsl:message>
  </xsl:template>

  <!-- Attributes keep their name, except xml:lang (lang) and ...URI (...Uri). -->
  <xsl:template match="@*" mode="attribute">
    <fn:string key="{if (name() = 'xml:lang') then 'lang' else replace(local-name(), 'URI$', 'Uri')}">{.}</fn:string>
  </xsl:template>

  <xsl:template match="d:identifier">
    <xsl:if test="@identifierType != 'DOI'">
      <xsl:message terminate="yes">DataCite JSON holds only a DOI as identifier, not {@identifierType}</xsl:message>
    </xsl:if>
    <fn:string key="doi">{.}</fn:string>
  </xsl:template>

  <!-- An empty list (<subjects/>) is left out. -->
  <xsl:template match="d:creators | d:titles | d:subjects | d:contributors | d:dates | d:relatedIdentifiers | d:descriptions | d:geoLocations | d:alternateIdentifiers | d:sizes | d:formats | d:rightsList | d:fundingReferences | d:relatedItems">
    <xsl:if test="*">
      <fn:array key="{local-name()}">
        <xsl:apply-templates select="*"/>
      </fn:array>
    </xsl:if>
  </xsl:template>

  <xsl:template match="d:creator | d:contributor">
    <fn:map>
      <xsl:apply-templates select="@*" mode="attribute"/>
      <xsl:apply-templates select="d:creatorName | d:contributorName | d:givenName | d:familyName"/>
      <xsl:if test="d:nameIdentifier">
        <fn:array key="nameIdentifiers">
          <xsl:apply-templates select="d:nameIdentifier"/>
        </fn:array>
      </xsl:if>
      <xsl:if test="d:affiliation">
        <fn:array key="affiliation">
          <xsl:apply-templates select="d:affiliation"/>
        </fn:array>
      </xsl:if>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:creatorName | d:contributorName">
    <fn:string key="name">{.}</fn:string>
    <xsl:apply-templates select="@*" mode="attribute"/>
  </xsl:template>

  <xsl:template match="d:givenName | d:familyName">
    <fn:string key="{local-name()}">{mts:text(., ())}</fn:string>
  </xsl:template>

  <xsl:template match="d:nameIdentifier">
    <fn:map>
      <fn:string key="nameIdentifier">{mts:text(., ('nameIdentifierScheme', 'schemeURI'))}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:affiliation">
    <fn:map>
      <fn:string key="name">{mts:text(., ('affiliationIdentifier', 'affiliationIdentifierScheme', 'schemeURI'))}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:title">
    <fn:map>
      <fn:string key="title">{.}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:publisher">
    <fn:map key="publisher">
      <fn:string key="name">{.}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:publicationYear">
    <fn:string key="publicationYear">{normalize-space()}</fn:string>
  </xsl:template>

  <!-- resourceType is left out when empty, as InvenioRDM does; the element is always there. -->
  <xsl:template match="d:resourceType">
    <fn:map key="types">
      <xsl:if test="string()">
        <fn:string key="resourceType">{.}</fn:string>
      </xsl:if>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <!-- An entry of a list: its text under the element's own name, and its attributes. -->
  <xsl:template match="d:subject | d:date | d:relatedIdentifier | d:alternateIdentifier | d:rights">
    <fn:map>
      <fn:string key="{local-name()}">{.}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <!-- A line break (<br/>) is a newline in the JSON; other whitespace is one space. -->
  <xsl:template match="d:description">
    <xsl:variable name="text" select="string-join(node() ! (if (self::d:br) then '&#10;' else replace(., '\s+', ' ')))"/>
    <fn:map>
      <fn:string key="description">{replace(replace($text, ' ?&#10; ?', '&#10;'), '^ | $', '')}</fn:string>
      <xsl:apply-templates select="@*" mode="attribute"/>
    </fn:map>
  </xsl:template>

  <!-- The JSON holds one place, point, box and polygon per location. -->
  <xsl:template match="d:geoLocation">
    <xsl:for-each-group select="*" group-by="local-name()">
      <xsl:if test="count(current-group()) > 1">
        <xsl:message terminate="yes">DataCite JSON holds one {current-grouping-key()} per geoLocation, not {count(current-group())}</xsl:message>
      </xsl:if>
    </xsl:for-each-group>
    <fn:map>
      <xsl:apply-templates select="*"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:geoLocationPlace">
    <fn:string key="geoLocationPlace">{mts:text(., ())}</fn:string>
  </xsl:template>

  <xsl:template match="d:geoLocationPoint | d:geoLocationBox">
    <fn:map key="{local-name()}">
      <xsl:apply-templates select="*"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:geoLocationPolygon">
    <fn:array key="geoLocationPolygon">
      <xsl:for-each select="*">
        <fn:map>
          <fn:map key="{local-name()}">
            <xsl:apply-templates select="*"/>
          </fn:map>
        </fn:map>
      </xsl:for-each>
    </fn:array>
  </xsl:template>

  <xsl:template match="d:pointLongitude | d:pointLatitude | d:westBoundLongitude | d:eastBoundLongitude | d:southBoundLatitude | d:northBoundLatitude">
    <fn:number key="{local-name()}">{xs:double(normalize-space())}</fn:number>
  </xsl:template>

  <xsl:template match="d:language | d:version">
    <fn:string key="{local-name()}">{.}</fn:string>
  </xsl:template>

  <xsl:template match="d:size | d:format">
    <fn:string>{.}</fn:string>
  </xsl:template>

  <xsl:template match="d:fundingReference">
    <fn:map>
      <xsl:apply-templates select="*"/>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:funderName">
    <fn:string key="funderName">{.}</fn:string>
  </xsl:template>

  <!-- An empty text next to attributes is left out: the attributes alone bring the element back. -->
  <xsl:template match="d:funderIdentifier | d:awardNumber">
    <xsl:if test="string() or not(@*)">
      <fn:string key="{local-name()}">{.}</fn:string>
    </xsl:if>
    <xsl:apply-templates select="@*" mode="attribute"/>
  </xsl:template>

  <xsl:template match="d:awardTitle">
    <fn:string key="awardTitle">{mts:text(., ())}</fn:string>
  </xsl:template>

  <xsl:template match="d:relatedItem">
    <fn:map>
      <xsl:apply-templates select="@*" mode="attribute"/>
      <xsl:apply-templates select="*"/>
    </fn:map>
  </xsl:template>

  <!-- As DataCite writes it: all attributes in the identifier's object, schemeURI with the XML's name. -->
  <xsl:template match="d:relatedItemIdentifier">
    <fn:map key="relatedItemIdentifier">
      <xsl:if test="string() or not(@*)">
        <fn:string key="relatedItemIdentifier">{.}</fn:string>
      </xsl:if>
      <xsl:for-each select="@*">
        <fn:string key="{local-name()}">{.}</fn:string>
      </xsl:for-each>
    </fn:map>
  </xsl:template>

  <xsl:template match="d:relatedItem/d:publicationYear" priority="1">
    <fn:string key="publicationYear">{normalize-space()}</fn:string>
  </xsl:template>

  <xsl:template match="d:relatedItem/(d:volume | d:issue | d:firstPage | d:lastPage | d:publisher | d:edition)" priority="1">
    <fn:string key="{local-name()}">{mts:text(., ())}</fn:string>
  </xsl:template>

  <xsl:template match="d:relatedItem/d:number" priority="1">
    <xsl:if test="string() or not(@*)">
      <fn:string key="number">{.}</fn:string>
    </xsl:if>
    <xsl:apply-templates select="@*" mode="attribute"/>
  </xsl:template>

  <!-- The text of an element that the XSD leaves untyped, which allows any content. -->
  <xsl:function name="mts:text" as="xs:string">
    <xsl:param name="element" as="element()"/>
    <xsl:param name="attributes" as="xs:string*"/>
    <xsl:variable name="extra" select="$element/*, $element/@*[not(name() = $attributes)]"/>
    <xsl:if test="exists($extra)">
      <xsl:message terminate="yes">Not supported in DataCite 4.7 JSON: {mts:path(head($extra))}</xsl:message>
    </xsl:if>
    <xsl:sequence select="string($element)"/>
  </xsl:function>

  <xsl:function name="mts:path" as="xs:string">
    <xsl:param name="node" as="node()"/>
    <xsl:sequence select="string-join(($node/ancestor-or-self::*/local-name(), $node[self::attribute()]/('@' || name())), '/')"/>
  </xsl:function>
</xsl:stylesheet>
