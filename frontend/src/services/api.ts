import axios, { AxiosResponse } from 'axios';

// Types for API responses
export interface ChatMessage {
  id: string;
  content: string;
  sender: 'user' | 'bot';
  timestamp: Date;
}

export interface FormData {
  name: string;
  email: string;
  phone: string;
  address: string;
  notes: string;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

export interface ChatResponse {
  response: string;
}

export interface AutoFillResponse {
  name?: string;
  email?: string;
  phone?: string;
  address?: string;
  notes?: string;
}

export interface SummaryResponse {
  summary: string;
}

// Configure axios instance
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

// API Service Class
class ApiService {
  /**
   * Send a message to the chatbot
   * @param sessionId - Current session ID
   * @param message - User message
   * @returns Bot response
   */
  async sendMessage(sessionId: string, message: string): Promise<ChatResponse> {
    try {
      const response: AxiosResponse<ApiResponse<ChatResponse>> = await api.post('/api/chat', {
        sessionId,
        message,
      });

      if (response.data.success && response.data.data) {
        return response.data.data;
      } else {
        throw new Error(response.data.error || 'Failed to send message');
      }
    } catch (error: any) {
      console.error('Error sending message:', error);
      throw new Error(error.response?.data?.error || 'Failed to send message');
    }
  }

  /**
   * Auto-fill form fields based on conversation context
   * @param sessionId - Current session ID
   * @returns Partial form data to fill
   */
  async autoFill(sessionId: string): Promise<AutoFillResponse> {
    try {
      const response: AxiosResponse<ApiResponse<AutoFillResponse>> = await api.post('/api/autofill', {
        sessionId,
      });

      if (response.data.success && response.data.data) {
        return response.data.data;
      } else {
        throw new Error(response.data.error || 'Failed to auto-fill form');
      }
    } catch (error: any) {
      console.error('Error auto-filling form:', error);
      throw new Error(error.response?.data?.error || 'Failed to auto-fill form');
    }
  }

  /**
   * Submit form data
   * @param sessionId - Current session ID
   * @param formData - Form data to submit
   * @returns Submission confirmation
   */
  async submitForm(sessionId: string, formData: FormData): Promise<{ success: boolean; caseId?: string }> {
    try {
      const response: AxiosResponse<ApiResponse<{ success: boolean; message: string; submissionId: string }>> = await api.post('/api/submitForm', {
        sessionId,
        formData,
      });

      if (response.data.success && response.data.data) {
        return {
          success: response.data.data.success,
          caseId: response.data.data.submissionId,
        };
      } else {
        throw new Error(response.data.error || 'Failed to submit form');
      }
    } catch (error: any) {
      console.error('Error submitting form:', error);
      throw new Error(error.response?.data?.error || 'Failed to submit form');
    }
  }

  /**
   * Get conversation summary
   * @param sessionId - Current session ID
   * @returns Conversation summary
   */
  async getSummary(sessionId: string): Promise<SummaryResponse> {
    try {
      const response: AxiosResponse<ApiResponse<SummaryResponse>> = await api.post('/api/summarize', {
        sessionId,
      });

      if (response.data.success && response.data.data) {
        return response.data.data;
      } else {
        throw new Error(response.data.error || 'Failed to get summary');
      }
    } catch (error: any) {
      console.error('Error getting summary:', error);
      throw new Error(error.response?.data?.error || 'Failed to get summary');
    }
  }

  /**
   * Generate a new session ID
   * @returns New session ID
   */
  generateSessionId(): string {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}

// Export singleton instance
export const apiService = new ApiService();
export default apiService;
