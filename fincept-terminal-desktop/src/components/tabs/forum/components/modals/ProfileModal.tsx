// Forum Tab Profile Modal Component
// Redesigned to follow Fincept Terminal UI Design System

import React from 'react';
import { useTranslation } from 'react-i18next';
import { X, User, MessageSquare, ThumbsUp, Award, Calendar, Edit3 } from 'lucide-react';
import type { ForumColors, ForumUser } from '../../types';

const FONT_FAMILY = '"IBM Plex Mono", "Consolas", monospace';

interface ProfileModalProps {
  show: boolean;
  colors: ForumColors;
  user: ForumUser | null;
  onClose: () => void;
}

export const ProfileModal: React.FC<ProfileModalProps> = ({
  show,
  colors,
  user,
  onClose
}) => {
  const { t } = useTranslation('forum');

  if (!show || !user) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.9)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000,
      padding: '20px'
    }}>
      <div style={{
        backgroundColor: colors.DARK_BG,
        border: `2px solid ${colors.ORANGE}`,
        borderRadius: '2px',
        width: '100%',
        maxWidth: '500px',
        maxHeight: '90vh',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: `0 8px 32px ${colors.ORANGE}30`
      }}>
        {/* Header */}
        <div style={{
          padding: '16px',
          backgroundColor: colors.HEADER_BG,
          borderBottom: `2px solid ${colors.ORANGE}`,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div style={{
            fontSize: '12px',
            fontWeight: 700,
            color: colors.ORANGE,
            letterSpacing: '0.5px',
            fontFamily: FONT_FAMILY
          }}>
            {t('profileModal.title').toUpperCase()}
          </div>
          <button
            onClick={onClose}
            style={{
              padding: '4px',
              backgroundColor: 'transparent',
              border: 'none',
              color: colors.GRAY,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              transition: 'color 0.2s'
            }}
            onMouseEnter={(e) => e.currentTarget.style.color = colors.WHITE}
            onMouseLeave={(e) => e.currentTarget.style.color = colors.GRAY}
          >
            <X size={16} />
          </button>
        </div>

        {/* Content */}
        <div className="forum-scroll" style={{
          flex: 1,
          overflowY: 'auto',
          padding: '24px'
        }}>
          {/* Avatar & Username */}
          <div style={{
            textAlign: 'center',
            marginBottom: '24px'
          }}>
            <div style={{
              width: '80px',
              height: '80px',
              borderRadius: '50%',
              backgroundColor: colors.PANEL_BG,
              border: `3px solid ${colors.ORANGE}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto 16px',
              fontSize: '32px',
              color: colors.ORANGE
            }}>
              <User size={40} />
            </div>
            <div style={{
              fontSize: '18px',
              fontWeight: 700,
              color: colors.WHITE,
              fontFamily: FONT_FAMILY,
              marginBottom: '4px'
            }}>
              @{user.username}
            </div>
            <div style={{
              fontSize: '10px',
              color: colors.GRAY,
              fontFamily: FONT_FAMILY,
              letterSpacing: '0.5px'
            }}>
              {t('profileModal.memberSince').toUpperCase()}: {user.joinDate}
            </div>
          </div>

          {/* Stats Grid */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(3, 1fr)',
            gap: '12px',
            marginBottom: '24px'
          }}>
            <div style={{
              padding: '16px',
              backgroundColor: colors.PANEL_BG,
              border: `1px solid ${colors.BORDER}`,
              borderRadius: '2px',
              textAlign: 'center'
            }}>
              <MessageSquare size={20} color={colors.CYAN} style={{ margin: '0 auto 8px' }} />
              <div style={{
                fontSize: '20px',
                fontWeight: 700,
                color: colors.CYAN,
                fontFamily: FONT_FAMILY
              }}>
                {user.posts}
              </div>
              <div style={{
                fontSize: '9px',
                color: colors.GRAY,
                fontFamily: FONT_FAMILY,
                letterSpacing: '0.5px'
              }}>
                {t('profileModal.posts').toUpperCase()}
              </div>
            </div>

            <div style={{
              padding: '16px',
              backgroundColor: colors.PANEL_BG,
              border: `1px solid ${colors.BORDER}`,
              borderRadius: '2px',
              textAlign: 'center'
            }}>
              <MessageSquare size={20} color={colors.PURPLE} style={{ margin: '0 auto 8px' }} />
              <div style={{
                fontSize: '20px',
                fontWeight: 700,
                color: colors.PURPLE,
                fontFamily: FONT_FAMILY
              }}>
                {user.comments}
              </div>
              <div style={{
                fontSize: '9px',
                color: colors.GRAY,
                fontFamily: FONT_FAMILY,
                letterSpacing: '0.5px'
              }}>
                {t('profileModal.comments').toUpperCase()}
              </div>
            </div>

            <div style={{
              padding: '16px',
              backgroundColor: colors.PANEL_BG,
              border: `1px solid ${colors.BORDER}`,
              borderRadius: '2px',
              textAlign: 'center'
            }}>
              <Award size={20} color={colors.YELLOW} style={{ margin: '0 auto 8px' }} />
              <div style={{
                fontSize: '20px',
                fontWeight: 700,
                color: colors.YELLOW,
                fontFamily: FONT_FAMILY
              }}>
                {user.reputation}
              </div>
              <div style={{
                fontSize: '9px',
                color: colors.GRAY,
                fontFamily: FONT_FAMILY,
                letterSpacing: '0.5px'
              }}>
                {t('profileModal.reputation').toUpperCase()}
              </div>
            </div>
          </div>

          {/* Bio */}
          <div style={{
            padding: '16px',
            backgroundColor: colors.PANEL_BG,
            border: `1px solid ${colors.BORDER}`,
            borderRadius: '2px',
            marginBottom: '16px'
          }}>
            <div style={{
              fontSize: '9px',
              fontWeight: 700,
              color: colors.GRAY,
              letterSpacing: '0.5px',
              fontFamily: FONT_FAMILY,
              marginBottom: '8px'
            }}>
              {t('profileModal.bio').toUpperCase()}
            </div>
            <div style={{
              fontSize: '11px',
              color: colors.WHITE,
              fontFamily: FONT_FAMILY,
              lineHeight: '1.6'
            }}>
              {user.bio || t('profileModal.noBio')}
            </div>
          </div>

          {/* Signature */}
          <div style={{
            padding: '16px',
            backgroundColor: colors.PANEL_BG,
            border: `1px solid ${colors.BORDER}`,
            borderRadius: '2px',
            marginBottom: '16px'
          }}>
            <div style={{
              fontSize: '9px',
              fontWeight: 700,
              color: colors.GRAY,
              letterSpacing: '0.5px',
              fontFamily: FONT_FAMILY,
              marginBottom: '8px'
            }}>
              {t('profileModal.signature').toUpperCase()}
            </div>
            <div style={{
              fontSize: '11px',
              color: colors.CYAN,
              fontFamily: FONT_FAMILY,
              fontStyle: 'italic'
            }}>
              {user.signature || t('profileModal.noSignature')}
            </div>
          </div>

          {/* Edit Profile Button */}
          <button
            style={{
              width: '100%',
              padding: '12px',
              backgroundColor: colors.ORANGE,
              border: 'none',
              borderRadius: '2px',
              color: colors.DARK_BG,
              fontSize: '10px',
              fontWeight: 700,
              letterSpacing: '0.5px',
              cursor: 'pointer',
              fontFamily: FONT_FAMILY,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              transition: 'all 0.2s'
            }}
            onMouseEnter={(e) => e.currentTarget.style.backgroundColor = colors.YELLOW}
            onMouseLeave={(e) => e.currentTarget.style.backgroundColor = colors.ORANGE}
          >
            <Edit3 size={14} />
            {t('profileModal.editProfile').toUpperCase()}
          </button>
        </div>
      </div>
    </div>
  );
};
