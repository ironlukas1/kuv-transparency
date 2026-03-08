import React, { useEffect, useState, useRef } from 'react';
import cytoscape from 'cytoscape';
import fcose from 'cytoscape-fcose';
import CytoscapeComponent from 'react-cytoscapejs';
import { fetchGraph, GraphResponse } from '../api/client';
import { useI18n } from '../i18n/I18nContext';

cytoscape.use(fcose);

interface Props {
  companyId: number;
}

export const GraphView: React.FC<Props> = ({ companyId }) => {
  const { t } = useI18n();
  const [graphData, setGraphData] = useState<GraphResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  useEffect(() => {
    const loadGraph = async () => {
      try {
        setLoading(true);
        const data = await fetchGraph(companyId);
        setGraphData(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Error fetching graph data');
      } finally {
        setLoading(false);
      }
    };
    loadGraph();
  }, [companyId]);

  const handleZoomIn = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 1.2);
    }
  };

  const handleZoomOut = () => {
    if (cyRef.current) {
      cyRef.current.zoom(cyRef.current.zoom() * 0.8);
    }
  };

  const handleFit = () => {
    if (cyRef.current) {
      cyRef.current.fit();
    }
  };

  if (loading) {
    return (
      <div className="h-[600px] w-full flex items-center justify-center bg-brand-black-light border border-brand-black-border rounded-xl">
        <span className="text-brand-teal animate-pulse">{t('loading')}</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="h-[600px] w-full flex items-center justify-center bg-brand-black-light border border-red-800 rounded-xl">
        <span className="text-red-400 font-semibold">{error}</span>
      </div>
    );
  }

  const elements = [
    ...(graphData?.nodes || []),
    ...(graphData?.edges || [])
  ];

  const stylesheet: cytoscape.StylesheetStyle[] = [
    {
      selector: 'node[type="company"]',
      style: {
        'background-color': '#5CE0D8',
        'label': 'data(label)',
        'shape': 'roundrectangle',
        'color': '#F5EFE0',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': '12px',
        'text-valign': 'bottom',
        'text-margin-y': 5,
        'width': 40,
        'height': 40,
      }
    },
    {
      selector: 'node[type="person"][kuv_type="management_substitute"]',
      style: {
        'background-color': '#f59e0b',
        'label': 'data(label)',
        'shape': 'ellipse',
        'color': '#F5EFE0',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': '12px',
        'text-valign': 'bottom',
        'text-margin-y': 5,
        'width': 30,
        'height': 30,
      }
    },
    {
      selector: 'node[type="person"][kuv_type="real_owner"]',
      style: {
        'background-color': '#5CE0D8',
        'label': 'data(label)',
        'shape': 'ellipse',
        'color': '#F5EFE0',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': '12px',
        'text-valign': 'bottom',
        'text-margin-y': 5,
        'width': 30,
        'height': 30,
      }
    },
    {
      selector: 'node[type="person"][kuv_type="unknown"], node[type="person"][!kuv_type]',
      style: {
        'background-color': '#666666',
        'label': 'data(label)',
        'shape': 'ellipse',
        'color': '#F5EFE0',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': '12px',
        'text-valign': 'bottom',
        'text-margin-y': 5,
        'width': 30,
        'height': 30,
      }
    },
    {
      selector: 'edge',
      style: {
        'width': 2,
        'line-color': 'rgba(92,224,216,0.4)',
        'target-arrow-color': 'rgba(92,224,216,0.7)',
        'target-arrow-shape': 'triangle',
        'curve-style': 'bezier',
        'label': 'data(relationship)',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': '10px',
        'color': '#DDD5C4',
        'text-rotation': 'autorotate',
        'text-margin-y': -10
      }
    }
  ];

  return (
    <div className="relative border border-brand-black-border rounded-xl overflow-hidden bg-brand-black-light cy-container">
      <div className="absolute top-4 left-4 z-10 flex gap-2 bg-brand-black/90 backdrop-blur p-2 rounded-lg border border-brand-black-border shadow-sm">
        <button onClick={handleZoomIn} className="px-3 py-1 bg-brand-black-light border border-brand-black-border text-brand-cream-dark rounded-lg text-sm font-medium hover:bg-brand-black-lighter transition-colors">
          {t('graph.zoomIn')}
        </button>
        <button onClick={handleZoomOut} className="px-3 py-1 bg-brand-black-light border border-brand-black-border text-brand-cream-dark rounded-lg text-sm font-medium hover:bg-brand-black-lighter transition-colors">
          {t('graph.zoomOut')}
        </button>
        <button onClick={handleFit} className="px-3 py-1 bg-brand-black-light border border-brand-black-border text-brand-cream-dark rounded-lg text-sm font-medium hover:bg-brand-black-lighter transition-colors">
          {t('graph.fit')}
        </button>
      </div>
      
      <CytoscapeComponent
        elements={CytoscapeComponent.normalizeElements(elements)}
        stylesheet={stylesheet}
        style={{ width: '100%', height: '600px' }}
        layout={{ name: 'fcose', animate: true, randomize: true } as cytoscape.LayoutOptions}
        cy={(cy) => { cyRef.current = cy; }}
        className="w-full h-[600px]"
      />
    </div>
  );
};