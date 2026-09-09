import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemberDetailPage, VectorRadar } from '../Pages.jsx';

const FULL_PROFILE = {
  id: 'm1',
  prenom: 'Sara',
  nom: 'Mansouri',
  email: 'sara@test.com',
  annee: '2A',
  specialite: 'AI',
  date_adhesion: '2024-01-01',
  is_active: true,
  photo: null,
  skills: [],
  certifications: [],
  current_score: 6.5,
};

const VECTORS = {
  member_id: 'm1',
  v_activity: 8.0,
  v_contribution: 5.5,
  v_learning: 3.2,
  v_consistency: 6.0,
  v_tenure: 5.0,
  penalty: 0.5,
  composite: 6.2,
  segment: 'Leaders',
  risk_pct: 3.0,
};

const noop = () => {};
const baseProps = {
  profile: FULL_PROFILE,
  skills: [],
  recommendations: [],
  onSaveInfo: noop,
  onAddSkill: noop,
  onRemoveSkill: noop,
  onAddCertification: noop,
  onDeleteCertification: noop,
  onRecalculate: noop,
  onClose: noop,
};

describe('v2 analytics UI (radar, segments, risk)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('VectorRadar renders an svg with all five axis labels', () => {
    render(<VectorRadar vectors={VECTORS} />);
    expect(screen.getByRole('img', { name: /engagement vector radar/i })).toBeInTheDocument();
    for (const label of ['Activity', 'Contribution', 'Learning', 'Consistency', 'Tenure']) {
      expect(screen.getByText(label)).toBeInTheDocument();
    }
  });

  it('shows segment, risk badge and composite when vectors exist', () => {
    render(<MemberDetailPage {...baseProps} vectors={VECTORS} />);
    expect(screen.getByText('Leaders')).toBeInTheDocument();
    expect(screen.getByTestId('risk-badge')).toHaveTextContent(/Low \(3%\)/);
    expect(screen.getByText(/v2 composite: 6\.2\/10/)).toBeInTheDocument();
  });

  it('risk badge escalates for high risk', () => {
    render(<MemberDetailPage {...baseProps} vectors={{ ...VECTORS, risk_pct: 22.0 }} />);
    expect(screen.getByTestId('risk-badge')).toHaveTextContent(/High \(22%\)/);
  });

  it('renders no analytics block when the cache is empty (graceful absence)', () => {
    render(<MemberDetailPage {...baseProps} vectors={null} />);
    expect(screen.queryByText(/Engagement profile \(v2\)/i)).not.toBeInTheDocument();
    expect(screen.queryByTestId('risk-badge')).not.toBeInTheDocument();
  });

  it('shows per-vector breakdown values', () => {
    render(<MemberDetailPage {...baseProps} vectors={VECTORS} />);
    // The bars section prints each vector's 0-10 value.
    expect(screen.getByText('8')).toBeInTheDocument();
    expect(screen.getByText('3.2')).toBeInTheDocument();
  });
});
