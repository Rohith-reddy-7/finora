// Google Sign-In API type definitions

declare global {
  interface Window {
    google: {
      accounts: {
        id: {
          initialize: (config: GoogleSignInConfig) => void
          renderButton: (elementId: HTMLElement | string, options: GoogleButtonOptions) => void
          prompt: (notificationCallback?: (notification: PromptNotification) => void) => void
          cancel: () => void
          onLoad: (callback: () => void) => void
        }
        oauth2: {
          initCodeClient: (config: CodeClientConfig) => CodeClient
          initTokenClient: (config: TokenClientConfig) => TokenClient
        }
      }
    }
  }
}

interface GoogleSignInConfig {
  client_id: string
  callback?: (response: CredentialResponse) => void
  auto_select?: boolean
  ux_mode?: 'popup' | 'redirect'
  prompt_parent_id?: string
  nonce?: string
  cancel_on_tap_outside?: boolean
  allowed_parent_origin?: string | string[]
  itp_support?: boolean
}

interface GoogleButtonOptions {
  type?: 'standard' | 'icon'
  theme?: 'outline' | 'filled_blue' | 'filled_black'
  size?: 'large' | 'medium' | 'small'
  text?: 'signin_with' | 'signin_with_extended' | 'signup_with' | 'continue_with'
  shape?: 'rectangular' | 'pill' | 'circle' | 'square'
  logo_alignment?: 'left' | 'center'
  width?: number | string
  locale?: string
  click_listener?: () => void
}

interface CredentialResponse {
  credential: string
  select_by: 'auto' | 'user' | 'user_1tap' | 'user_2tap' | 'btn' | 'btn_confirm' | 'btn_add_session' | 'btn_confirm_add_session'
  clientId: string
}

interface PromptNotification {
  isNotDisplayed?: () => boolean
  isSkippedMoment?: () => boolean
  isDismissedMoment?: () => boolean
  isDismissedMomentRetried?: () => boolean
  getNotDisplayedReason?: () => string
  getSkippedReason?: () => string
  getDismissedReason?: () => string
  getMomentType?: () => string
}

interface CodeClientConfig {
  client_id: string
  ux_mode?: 'popup' | 'redirect'
  redirect_uri?: string
  scope?: string
  state?: string
  include_granted_scopes?: boolean
  prompt?: string
  enable_granular_consent?: boolean
  login_uri?: string
  native_callback?: (response: any) => void
  error_callback?: (error: any) => void
  hosted_domain?: string
  cookie_policy?: string
  fetch_basic_profile?: boolean
  account_selector_uri?: string
}

interface CodeClient {
  requestCode: () => void
}

interface TokenClientConfig {
  client_id: string
  scope?: string
  prompt?: string
  enable_granular_consent?: boolean
  callback: (response: TokenResponse) => void
  error_callback?: (error: any) => void
  hosted_domain?: string
  hint?: string
  state?: string
}

interface TokenResponse {
  access_token: string
  expires_in: number
  scope: string
  token_type: string
}

interface TokenClient {
  requestAccessToken: (overrideScopeOrHint?: { scope?: string; hint?: string }) => void
}

export {}
