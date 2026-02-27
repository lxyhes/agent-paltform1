// Maritime Tab Right Panel - Route Details, Vessel Search, Markers

import React from 'react';
import { useTranslation } from 'react-i18next';
import type { VesselData } from '@/services/maritime/marineApi';
import type { TradeRoute, MarkerData, PresetLocation } from '../types';

interface RightPanelProps {
  selectedRoute: TradeRoute | null;
  // Vessel Search
  searchImo: string;
  onSearchImoChange: (imo: string) => void;
  onSearchVessel: () => void;
  searchingVessel: boolean;
  searchResult: VesselData | null;
  searchError: string | null;
  // Markers
  markerType: MarkerData['type'];
  onMarkerTypeChange: (type: MarkerData['type']) => void;
  presetLocations: PresetLocation[];
  onAddPreset: (preset: PresetLocation) => void;
  markers: MarkerData[];
  tradeRoutesCount: number;
}

export const RightPanel: React.FC<RightPanelProps> = ({
  selectedRoute,
  searchImo,
  onSearchImoChange,
  onSearchVessel,
  searchingVessel,
  searchResult,
  searchError,
  markerType,
  onMarkerTypeChange,
  presetLocations,
  onAddPreset,
  markers,
  tradeRoutesCount
}) => {
  return (
    <div style={{
      width: '280px',
      borderLeft: '1px solid #1a1a1a',
      display: 'flex',
      flexDirection: 'column',
      background: '#000',
      flexShrink: 0
    }}>
      {/* Selected Route Details */}
      {selectedRoute && (
        <RouteDetails route={selectedRoute} />
      )}

      {/* Vessel Search by IMO */}
      <VesselSearch
        searchImo={searchImo}
        onSearchImoChange={onSearchImoChange}
        onSearch={onSearchVessel}
        searching={searchingVessel}
        result={searchResult}
        error={searchError}
      />

      {/* Add Markers */}
      <MarkerControls
        markerType={markerType}
        onMarkerTypeChange={onMarkerTypeChange}
        presetLocations={presetLocations}
        onAddPreset={onAddPreset}
      />

      {/* Markers List */}
      <MarkersList markers={markers} />

      {/* System Status */}
      <SystemStatus tradeRoutesCount={tradeRoutesCount} />
    </div>
  );
};

// Sub-components
interface RouteDetailsProps {
  route: TradeRoute;
}

const RouteDetails: React.FC<RouteDetailsProps> = ({ route }) => {
  const { t } = useTranslation('maritime');

  const getStatusColor = (status: TradeRoute['status']) => {
    switch (status) {
      case 'critical': return '#ff0000';
      case 'delayed': return '#ffd700';
      default: return '#00ff00';
    }
  };

  const getStatusText = (status: TradeRoute['status']) => {
    switch (status) {
      case 'critical': return t('header.critical');
      case 'delayed': return t('tradeCorridors.delayed');
      default: return t('tradeCorridors.active');
    }
  };

  return (
    <div style={{ padding: '12px', borderBottom: '1px solid #1a1a1a' }}>
      <div style={{ color: '#00ff00', fontSize: '10px', fontWeight: 'bold', marginBottom: '8px', letterSpacing: '1px' }}>
        {t('routes.title')}
      </div>
      <div style={{ background: '#0a0a0a', border: '1px solid #1a1a1a', padding: '10px' }}>
        <div style={{ color: '#0ff', fontSize: '11px', fontWeight: 'bold', marginBottom: '8px' }}>
          {route.name}
        </div>
        <div style={{ display: 'grid', gap: '6px', fontSize: '9px' }}>
          <DetailRow label={`${t('tradeCorridors.value')}:`} value={route.value} />
          <DetailRow
            label={`${t('routes.status')}:`}
            value={getStatusText(route.status).toUpperCase()}
            valueColor={getStatusColor(route.status)}
          />
          <DetailRow label={`${t('routes.activeVessels')}:`} value={route.vessels.toString()} />
          <DetailRow label={`${t('routes.waypoints')}:`} value={route.coordinates.length.toString()} />
        </div>
      </div>
    </div>
  );
};

interface DetailRowProps {
  label: string;
  value: string;
  valueColor?: string;
}

const DetailRow: React.FC<DetailRowProps> = ({ label, value, valueColor = '#fff' }) => (
  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
    <span style={{ color: '#888' }}>{label}</span>
    <span style={{ color: valueColor }}>{value}</span>
  </div>
);

interface VesselSearchProps {
  searchImo: string;
  onSearchImoChange: (imo: string) => void;
  onSearch: () => void;
  searching: boolean;
  result: VesselData | null;
  error: string | null;
}

const VesselSearch: React.FC<VesselSearchProps> = ({
  searchImo,
  onSearchImoChange,
  onSearch,
  searching,
  result,
  error
}) => {
  const { t } = useTranslation('maritime');

  return (
    <div style={{ padding: '12px', borderBottom: '1px solid #1a1a1a' }}>
      <div style={{ color: '#00ff00', fontSize: '10px', fontWeight: 'bold', marginBottom: '8px', letterSpacing: '1px' }}>
        {t('vesselSearch.title')}
      </div>

      <div style={{ marginBottom: '8px' }}>
        <div style={{ color: '#888', fontSize: '8px', marginBottom: '4px' }}>{t('vesselSearch.imoNumber')}</div>
        <div style={{ display: 'flex', gap: '4px' }}>
          <input
            type="text"
            value={searchImo}
            onChange={(e) => onSearchImoChange(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && onSearch()}
            placeholder={t('vesselSearch.placeholder')}
            style={{
              flex: 1,
              background: '#0a0a0a',
              color: '#0ff',
              border: '1px solid #1a1a1a',
              padding: '6px',
              fontSize: '9px',
              outline: 'none'
            }}
          />
          <button
            onClick={onSearch}
            disabled={searching}
            style={{
              background: searching ? '#1a1a1a' : '#0ff',
              color: searching ? '#888' : '#000',
              border: '1px solid #0ff',
              padding: '6px 12px',
              fontSize: '9px',
              cursor: searching ? 'not-allowed' : 'pointer',
              fontWeight: 'bold'
            }}
          >
            {searching ? t('vesselSearch.searching') : t('vesselSearch.track')}
          </button>
        </div>
      </div>

      {error && (
        <div style={{
          background: 'rgba(255, 0, 0, 0.1)',
          border: '1px solid #ff0000',
          padding: '6px',
          fontSize: '8px',
          color: '#ff0000',
          marginBottom: '8px'
        }}>
          ⚠ {error}
        </div>
      )}

      {result && (
        <div style={{
          background: '#0a0a0a',
          border: '1px solid #0ff',
          padding: '8px',
          fontSize: '9px',
          marginBottom: '8px'
        }}>
          <div style={{ color: '#0ff', fontWeight: 'bold', marginBottom: '6px' }}>{result.name}</div>
          <div style={{ display: 'grid', gap: '4px', color: '#fff' }}>
            <DetailRow label={`${t('vesselSearch.imo')}:`} value={result.imo} />
            <DetailRow
              label={`${t('tracking.position')}:`}
              value={`${parseFloat(result.last_pos_latitude).toFixed(4)}°, ${parseFloat(result.last_pos_longitude).toFixed(4)}°`}
            />
            <DetailRow label={`${t('tracking.speed')}:`} value={`${result.last_pos_speed} ${t('metrics.speed')}`} />
            {result.route_from_port_name && (
              <DetailRow label={`${t('routes.origin')}:`} value={result.route_from_port_name} />
            )}
            {result.route_to_port_name && (
              <DetailRow label={`${t('routes.destination')}:`} value={result.route_to_port_name} />
            )}
          </div>
        </div>
      )}
    </div>
  );
};

interface MarkerControlsProps {
  markerType: MarkerData['type'];
  onMarkerTypeChange: (type: MarkerData['type']) => void;
  presetLocations: PresetLocation[];
  onAddPreset: (preset: PresetLocation) => void;
}

const MarkerControls: React.FC<MarkerControlsProps> = ({
  markerType,
  onMarkerTypeChange,
  presetLocations,
  onAddPreset
}) => {
  const { t } = useTranslation('maritime');

  return (
    <div style={{ padding: '12px', borderBottom: '1px solid #1a1a1a' }}>
      <div style={{ color: '#00ff00', fontSize: '10px', fontWeight: 'bold', marginBottom: '8px', letterSpacing: '1px' }}>
        {t('vesselSearch.addTarget')}
      </div>

      <div style={{ marginBottom: '8px' }}>
        <div style={{ color: '#888', fontSize: '8px', marginBottom: '4px' }}>{t('vesselSearch.targetType')}</div>
        <select
          value={markerType}
          onChange={(e) => onMarkerTypeChange(e.target.value as MarkerData['type'])}
          style={{
            width: '100%',
            background: '#0a0a0a',
            color: '#0ff',
            border: '1px solid #1a1a1a',
            padding: '6px',
            fontSize: '9px'
          }}
        >
          <option value="Ship">🚢 {t('vessels.type')}</option>
          <option value="Port">⚓ {t('ports.name')}</option>
          <option value="Industry">🏭 {t('vessels.industry')}</option>
          <option value="Bank">🏦 {t('vessels.bank')}</option>
          <option value="Exchange">💱 {t('vessels.exchange')}</option>
        </select>
      </div>

      <div style={{ color: '#888', fontSize: '8px', marginBottom: '8px' }}>{t('vesselSearch.quickAdd')}</div>
      <div style={{ display: 'grid', gap: '4px' }}>
        {presetLocations.map((preset, idx) => (
          <button
            key={idx}
            onClick={() => onAddPreset(preset)}
            style={{
              background: '#0a0a0a',
              color: '#fff',
              border: '1px solid #1a1a1a',
              padding: '6px',
              fontSize: '9px',
              cursor: 'pointer',
              textAlign: 'left'
            }}
            onMouseEnter={(e) => (e.currentTarget.style.borderColor = '#0ff')}
            onMouseLeave={(e) => (e.currentTarget.style.borderColor = '#1a1a1a')}
          >
            {preset.name}
          </button>
        ))}
      </div>
    </div>
  );
};

interface MarkersListProps {
  markers: MarkerData[];
}

const MarkersList: React.FC<MarkersListProps> = ({ markers }) => {
  const { t } = useTranslation('maritime');

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '12px', minHeight: 0 }}>
      <div style={{ color: '#00ff00', fontSize: '10px', fontWeight: 'bold', marginBottom: '8px', letterSpacing: '1px' }}>
        {t('vesselSearch.trackedTargets')} ({markers.length})
      </div>
      {markers.length === 0 ? (
        <div style={{ color: '#444', fontSize: '9px', fontStyle: 'italic', padding: '8px' }}>
          {t('vesselSearch.noTargets')}
        </div>
      ) : (
        markers.map((marker, idx) => (
          <div
            key={idx}
            style={{
              background: '#0a0a0a',
              border: '1px solid #1a1a1a',
              padding: '8px',
              marginBottom: '6px',
              fontSize: '9px'
            }}
          >
            <div style={{ color: '#0ff', fontWeight: 'bold', marginBottom: '4px' }}>{marker.title}</div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: '#888' }}>{t('vesselSearch.type')}: {marker.type}</span>
              <span style={{ color: '#666', fontSize: '8px' }}>
                {marker.lat.toFixed(2)}°, {marker.lng.toFixed(2)}°
              </span>
            </div>
          </div>
        ))
      )}
    </div>
  );
};

interface SystemStatusProps {
  tradeRoutesCount: number;
}

const SystemStatus: React.FC<SystemStatusProps> = ({ tradeRoutesCount }) => {
  const { t } = useTranslation('maritime');

  return (
    <div style={{ padding: '12px', borderTop: '1px solid #1a1a1a', background: '#0a0a0a' }}>
      <div style={{ color: '#00ff00', fontSize: '9px', fontWeight: 'bold', marginBottom: '6px' }}>
        {t('systemStatus.title')}
      </div>
      <div style={{ fontSize: '8px', color: '#888', lineHeight: '1.4' }}>
        <StatusLine color="#0ff" text={t('systemStatus.globeActive')} />
        <StatusLine color="#0ff" text={t('systemStatus.satelliteImagery')} />
        <StatusLine color="#0ff" text={t('systemStatus.aisFeed')} />
        <StatusLine color="rgba(138, 43, 226, 0.9)" text={t('systemStatus.vesselTracking')} />
        <StatusLine color="rgba(255, 200, 100, 0.95)" text={t('systemStatus.airTraffic')} />
        <StatusLine color="#0ff" text={`${t('systemStatus.maritimeRoutes')}: ${tradeRoutesCount} ${t('routes.corridors')}`} />
        <div style={{
          marginTop: '8px',
          padding: '6px',
          background: '#000',
          border: '1px solid #1a1a1a',
          color: '#ffd700'
        }}>
          [WARN] {t('systemStatus.classification')}
        </div>
      </div>
    </div>
  );
};

interface StatusLineProps {
  color: string;
  text: string;
}

const StatusLine: React.FC<StatusLineProps> = ({ color, text }) => (
  <div style={{ marginBottom: '4px' }}>
    <span style={{ color }}>●</span> {text}
  </div>
);
