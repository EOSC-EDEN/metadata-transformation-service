<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:d="http://datacite.org/schema/kernel-4"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
    xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:r="urn:mts:field-mappings" exclude-result-prefixes="d r xs">
  <xsl:output method="xml" indent="yes" encoding="UTF-8"/>
  <xsl:mode on-no-match="shallow-skip"/>
  <xsl:template match="/d:resource">
    <xsl:variable name="rendered" as="document-node()">
      <xsl:document><xsl:apply-templates select="*"/></xsl:document>
    </xsl:variable>
    <xsl:call-template name="r:report"><xsl:with-param name="rendered" select="$rendered"/></xsl:call-template>
    <oai_dc:dc><xsl:sequence select="$rendered/dc:*"/></oai_dc:dc>
  </xsl:template>
  <xsl:template name="literal">
    <xsl:param name="term"/>
    <xsl:variable name="lang" select="ancestor-or-self::*[@xml:lang][1]/@xml:lang"/>
    <xsl:variable name="normalized" select="string(.) ne normalize-space(.)"/>
    <xsl:sequence select="r:use(., concat('dc:', $term),
        if ($normalized) then 'normalized' else 'mapped',
        if ($normalized) then 'Normalized whitespace.' else 'Copied the field value.')"/>
    <xsl:sequence select="r:use($lang, concat('dc:', $term, '/@xml:lang'), 'mapped', 'Copied the language tag.')"/>
    <xsl:element name="dc:{$term}">
      <xsl:copy-of select="$lang"/>
      <xsl:value-of select="normalize-space(.)"/>
    </xsl:element>
  </xsl:template>
  <xsl:template match="d:identifier | d:alternateIdentifier">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'identifier'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:creatorName">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'creator'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:contributorName">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'contributor'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:title">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'title'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:publisher">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'publisher'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:publicationYear | d:date">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'date'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:date[@dateType='Coverage'] | d:geoLocationPlace">
    <xsl:sequence select="r:use(@dateType, 'dc:coverage', 'normalized', 'Temporal coverage determined the target element.')"/>
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'coverage'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:subject">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'subject'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:language">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'language'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:relatedIdentifier">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'relation'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:relatedIdentifier[@relationType='IsDerivedFrom']">
    <xsl:sequence select="r:use(@relationType, 'dc:source', 'normalized', 'Derivation determined the target element.')"/>
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'source'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:size | d:format">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'format'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:description">
    <xsl:call-template name="literal"><xsl:with-param name="term" select="'description'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="d:resourceType">
    <xsl:sequence select="r:use(@resourceTypeGeneral, 'dc:type', 'mapped', 'Copied the general resource type.')"/>
    <xsl:if test="normalize-space() eq @resourceTypeGeneral">
      <xsl:sequence select="r:use(., 'dc:type', 'normalized', 'Identical general and specific values share one output.')"/>
    </xsl:if>
    <dc:type><xsl:value-of select="@resourceTypeGeneral"/></dc:type>
    <xsl:if test="normalize-space() and normalize-space() ne @resourceTypeGeneral">
      <xsl:call-template name="literal"><xsl:with-param name="term" select="'type'"/></xsl:call-template>
    </xsl:if>
  </xsl:template>
  <xsl:template match="d:rights">
    <xsl:sequence select="r:use(@rightsURI[normalize-space()], 'dc:rights', 'mapped', 'Exported the licence URI.')"/>
    <xsl:if test="normalize-space()">
      <xsl:call-template name="literal"><xsl:with-param name="term" select="'rights'"/></xsl:call-template>
    </xsl:if>
    <xsl:if test="normalize-space(@rightsURI) and @rightsURI ne normalize-space()">
      <dc:rights><xsl:value-of select="@rightsURI"/></dc:rights>
    </xsl:if>
  </xsl:template>
  <xsl:template match="d:version">
    <xsl:sequence select="r:use(., 'dc:description', 'flattened', 'Rendered the version as a text note.')"/>
    <dc:description>Version: <xsl:value-of select="."/></dc:description>
  </xsl:template>
  <xsl:template match="d:geoLocationPoint">
    <xsl:sequence select="r:use(. | d:pointLongitude | d:pointLatitude, 'dc:coverage', 'flattened', 'Rendered the geometry as labelled coordinate text.')"/>
    <dc:coverage>Point (longitude latitude): <xsl:value-of select="d:pointLongitude, d:pointLatitude" separator=" "/></dc:coverage>
  </xsl:template>
  <xsl:template match="d:geoLocationBox">
    <xsl:sequence select="r:use(. | d:westBoundLongitude | d:eastBoundLongitude | d:southBoundLatitude | d:northBoundLatitude, 'dc:coverage', 'flattened', 'Rendered the geometry as labelled coordinate text.')"/>
    <dc:coverage>Bounding box (west east south north): <xsl:value-of select="d:westBoundLongitude, d:eastBoundLongitude, d:southBoundLatitude, d:northBoundLatitude" separator=" "/></dc:coverage>
  </xsl:template>
  <xsl:template match="d:geoLocationPolygon">
    <xsl:sequence select="r:use(. | d:polygonPoint/(d:pointLongitude | d:pointLatitude), 'dc:coverage', 'flattened', 'Rendered the geometry as labelled coordinate text.')"/>
    <dc:coverage>Polygon (longitude latitude): <xsl:value-of select="d:polygonPoint ! string-join((d:pointLongitude, d:pointLatitude), ' ')" separator=", "/></dc:coverage>
  </xsl:template>
  <xsl:template match="d:fundingReference">
    <xsl:sequence select="r:use(. | d:funderName | d:funderIdentifier | d:awardNumber | d:awardNumber/@awardURI | d:awardTitle, 'dc:description', 'flattened', 'Combined funding details into one acknowledgement.')"/>
    <dc:description>
      <xsl:text>Funding: </xsl:text><xsl:value-of select="d:funderName"/>
      <xsl:if test="d:funderIdentifier"> (funder ID: <xsl:value-of select="d:funderIdentifier"/>)</xsl:if>
      <xsl:if test="d:awardNumber">. Award: <xsl:value-of select="d:awardNumber"/></xsl:if>
      <xsl:if test="d:awardNumber/@awardURI"> (<xsl:value-of select="d:awardNumber/@awardURI"/>)</xsl:if>
      <xsl:if test="d:awardTitle">. <xsl:value-of select="d:awardTitle"/></xsl:if>
    </dc:description>
  </xsl:template>
  <!-- A related item's descriptive fields belong to the cited work. -->
  <xsl:template match="d:relatedItem">
    <xsl:for-each select="(d:relatedItemIdentifier[normalize-space()], d:titles/d:title[normalize-space()])[1]">
      <xsl:call-template name="literal"><xsl:with-param name="term" select="'relation'"/></xsl:call-template>
    </xsl:for-each>
  </xsl:template>

  <!-- Record-specific field and information-loss reporting. -->
  <!-- Crosswalk templates identify the source nodes used by their actual branch. -->
  <xsl:function name="r:use" as="element(r:use)*">
    <xsl:param name="nodes" as="node()*"/>
    <xsl:param name="target" as="xs:string"/>
    <xsl:param name="outcome" as="xs:string"/>
    <xsl:param name="reason" as="xs:string"/>
    <xsl:for-each select="$nodes">
      <r:use id="{generate-id()}" target="{$target}" outcome="{$outcome}" reason="{$reason}"/>
    </xsl:for-each>
  </xsl:function>
  <xsl:variable name="r:loss-reasons" select="map{
    'contributorType': 'Simple DC records contributor names without a role.',
    'titleType': 'Simple DC titles carry no subtitle, translation or alternative-title qualifier.',
    'dateType': 'The date literal carries no lifecycle event type.',
    'relationType': 'A generic relation loses its predicate and direction.',
    'descriptionType': 'Simple DC descriptions have no description-type qualifier.',
    'identifierType': 'The identifier value carries no scheme attribute.',
    'nameIdentifier': 'Simple DC has no field linking an authority identifier to this agent.',
    'affiliation': 'Simple DC has no field linking an affiliation to this agent.',
    'subjectScheme': 'Simple DC exports the subject label without its vocabulary.',
    'classificationCode': 'Simple DC exports the subject label without its classification code.'
  }"/>
  <xsl:key name="r:by-id" match="r:use" use="@id"/>
  <xsl:template name="r:report">
    <xsl:param name="rendered" as="document-node()"/>
    <xsl:variable name="rows" as="element(row)*">
      <!-- Containers only count when explicitly flattened. Ignore XML plumbing. -->
      <xsl:for-each select="descendant-or-self::* | descendant-or-self::*/@*">
        <xsl:variable name="used" select="key('r:by-id', generate-id(), $rendered)"/>
        <xsl:if test="($used or self::attribute() or not(*)) and
                      namespace-uri() ne 'http://www.w3.org/2001/XMLSchema-instance'">
          <xsl:variable name="path" select="string-join((
              ancestor-or-self::*[parent::*] ! local-name(),
              self::attribute() ! concat('@', name())), '/')"/>
          <xsl:choose>
            <xsl:when test="$used">
              <xsl:for-each-group select="$used" group-by="@target, @outcome, @reason" composite="yes">
                <row source="{$path}" target="{@target}" outcome="{@outcome}" reason="{@reason}"/>
              </xsl:for-each-group>
            </xsl:when>
            <xsl:otherwise>
              <row source="{$path}" target="" outcome="omitted"
                   reason="{if (ancestor::*[local-name()='relatedItem'])
                            then 'Related-item citation detail is outside the exported relation.'
                            else ($r:loss-reasons(local-name()), 'This crosswalk has no output field for this source detail.')[1]}"/>
            </xsl:otherwise>
          </xsl:choose>
        </xsl:if>
      </xsl:for-each>
    </xsl:variable>
    <xsl:variable name="entries" as="map(*)*">
      <xsl:for-each-group select="$rows" group-by="@source, @target, @outcome, @reason" composite="yes">
        <xsl:sequence select="map{
          'source': string(@source), 'target': @target[. ne ''] ! string(),
          'outcome': string(@outcome), 'count': count(current-group()), 'reason': string(@reason)
        }"/>
      </xsl:for-each-group>
    </xsl:variable>
    <xsl:message select="concat('MTS_FIELD_MAPPINGS ', serialize(array{$entries}, map{'method':'json'}))"/>
  </xsl:template>
</xsl:stylesheet>
