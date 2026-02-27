// NewsAPI - 新闻数据API
const NEWSAPI_BASE = 'https://newsapi.org/v2';
const NEWSAPI_KEY = 'bc0c035503bf4af883e7a3e4ad66bb4b';

export interface NewsEvent {
  url?: string;
  domain?: string;
  event_category?: string;
  matched_keywords?: string;
  city?: string;
  country?: string;
  latitude?: number;
  longitude?: number;
  extracted_date?: string;
  created_at?: string;
}

export interface NewsEventsResponse {
  success: boolean;
  events: NewsEvent[];
  total: number;
  page: number;
  limit: number;
  message?: string;
  error_code?: string;
  pagination?: {
    current_page: number;
    total_pages: number;
    total_events: number;
    events_per_page: number;
    has_next: boolean;
    has_prev: boolean;
  };
  credits_used?: number;
  remaining_credits?: number;
}

export interface UniqueCity {
  city: string;
  country: string;
}

export interface UniqueCountry {
  country: string;
  event_count: number;
}

export interface UniqueCategory {
  event_category: string;
  event_count: number;
}

// NewsAPI 返回的文章结构
interface NewsAPIArticle {
  source: {
    id: string | null;
    name: string;
  };
  author: string | null;
  title: string;
  description: string | null;
  url: string;
  urlToImage: string | null;
  publishedAt: string;
  content: string | null;
}

// 城市坐标映射表
const CITY_COORDINATES: { [key: string]: { lat: number; lng: number; country: string } } = {
  'kyiv': { lat: 50.4501, lng: 30.5234, country: 'Ukraine' },
  'kiev': { lat: 50.4501, lng: 30.5234, country: 'Ukraine' },
  'moscow': { lat: 55.7558, lng: 37.6173, country: 'Russia' },
  'damascus': { lat: 33.5138, lng: 36.2765, country: 'Syria' },
  'aleppo': { lat: 36.2021, lng: 37.1343, country: 'Syria' },
  'tel aviv': { lat: 32.0853, lng: 34.7818, country: 'Israel' },
  'jerusalem': { lat: 31.7683, lng: 35.2137, country: 'Israel' },
  'gaza': { lat: 31.5017, lng: 34.4668, country: 'Palestine' },
  'baghdad': { lat: 33.3152, lng: 44.3661, country: 'Iraq' },
  'kabul': { lat: 34.5553, lng: 69.2075, country: 'Afghanistan' },
  'sanaa': { lat: 15.3694, lng: 44.1910, country: 'Yemen' },
  'beijing': { lat: 39.9042, lng: 116.4074, country: 'China' },
  'washington': { lat: 38.9072, lng: -77.0369, country: 'USA' },
  'london': { lat: 51.5074, lng: -0.1278, country: 'UK' },
  'paris': { lat: 48.8566, lng: 2.3522, country: 'France' },
  'berlin': { lat: 52.5200, lng: 13.4050, country: 'Germany' },
  'tokyo': { lat: 35.6762, lng: 139.6503, country: 'Japan' },
  'tehran': { lat: 35.6892, lng: 51.3890, country: 'Iran' },
  'cairo': { lat: 30.0444, lng: 31.2357, country: 'Egypt' },
  'tripoli': { lat: 32.8872, lng: 13.1913, country: 'Libya' },
  'khartoum': { lat: 15.5007, lng: 32.5599, country: 'Sudan' },
  'rangoon': { lat: 16.8661, lng: 96.1951, country: 'Myanmar' },
  'yangon': { lat: 16.8661, lng: 96.1951, country: 'Myanmar' },
  'naypyidaw': { lat: 19.7633, lng: 96.0785, country: 'Myanmar' },
};

// 从标题或内容中提取城市
function extractCityFromText(text: string): { city: string; country: string; lat: number; lng: number } | null {
  const lowerText = text.toLowerCase();

  for (const [cityName, coords] of Object.entries(CITY_COORDINATES)) {
    if (lowerText.includes(cityName)) {
      return {
        city: cityName.charAt(0).toUpperCase() + cityName.slice(1),
        country: coords.country,
        lat: coords.lat,
        lng: coords.lng
      };
    }
  }

  return null;
}

// 根据分类获取搜索关键词
function getKeywordsForCategory(category?: string): string {
  if (!category) return 'war OR conflict OR military OR attack';

  const categoryLower = category.toLowerCase();
  if (categoryLower.includes('terror')) return 'terrorist OR terrorism OR attack OR bombing';
  if (categoryLower.includes('conflict') || categoryLower.includes('war')) return 'war OR conflict OR military OR invasion';
  if (categoryLower.includes('protest')) return 'protest OR demonstration OR riot OR unrest';
  return 'war OR conflict OR military OR attack';
}

export class NewsEventsService {
  /**
   * 从 NewsAPI 获取新闻事件
   */
  static async getNewsEvents(
    apiKey: string,
    options: {
      country?: string;
      city?: string;
      cities?: string;
      event_category?: string;
      page?: number;
      limit?: number;
    } = {}
  ): Promise<NewsEventsResponse> {
    try {
      // 构建查询
      let query = getKeywordsForCategory(options.event_category);

      // 添加国家筛选
      if (options.country) {
        query += ` AND ${options.country}`;
      }

      // 添加城市筛选
      if (options.city) {
        query += ` AND ${options.city}`;
      }

      const page = options.page || 1;
      const pageSize = Math.min(options.limit || 100, 100);

      const params = new URLSearchParams({
        q: query,
        language: 'en',
        sortBy: 'publishedAt',
        page: page.toString(),
        pageSize: pageSize.toString(),
        apiKey: NEWSAPI_KEY
      });

      const url = `${NEWSAPI_BASE}/everything?${params.toString()}`;
      console.log('[NewsAPI] Fetching:', url.replace(NEWSAPI_KEY, '***'));

      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'User-Agent': 'FinceptTerminal/1.0 (Geopolitics News Aggregator)'
        }
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.error('[NewsAPI] Error response:', errorData);
        throw new Error(`NewsAPI returned ${response.status}: ${errorData.message || 'Unknown error'}`);
      }

      const data = await response.json();

      if (data.status !== 'ok') {
        throw new Error(data.message || 'NewsAPI request failed');
      }

      // 转换 NewsAPI 格式为我们的 NewsEvent 格式
      const events: NewsEvent[] = [];

      if (data.articles && Array.isArray(data.articles)) {
        data.articles.forEach((article: NewsAPIArticle, index: number) => {
          // 从标题和内容中提取城市
          const location = extractCityFromText(article.title + ' ' + (article.description || ''));

          // 从 URL 提取域名
          const domain = article.url ? new URL(article.url).hostname.replace('www.', '') : 'unknown';

          events.push({
            url: article.url,
            domain: domain,
            event_category: options.event_category || 'conflict',
            matched_keywords: query,
            city: location?.city || 'Unknown',
            country: location?.country || options.country || 'Unknown',
            latitude: location?.lat || 0,
            longitude: location?.lng || 0,
            extracted_date: article.publishedAt,
            created_at: new Date().toISOString()
          });
        });
      }

      // 只返回有坐标的事件
      const eventsWithCoords = events.filter(e => e.latitude !== 0 && e.longitude !== 0);

      return {
        success: true,
        events: eventsWithCoords,
        total: eventsWithCoords.length,
        page: page,
        limit: pageSize,
        pagination: {
          current_page: page,
          total_pages: Math.ceil((data.totalResults || 0) / pageSize),
          total_events: eventsWithCoords.length,
          events_per_page: pageSize,
          has_next: events.length === pageSize,
          has_prev: page > 1
        }
      };
    } catch (error) {
      console.error('[NewsAPI] API error:', error);
      return {
        success: false,
        events: [],
        total: 0,
        page: options.page || 1,
        limit: options.limit || 100,
        message: error instanceof Error ? error.message : 'Failed to fetch events from NewsAPI',
        error_code: 'NEWSAPI_ERROR'
      };
    }
  }

  /**
   * 获取唯一城市列表
   */
  static async getUniqueCities(apiKey: string, country?: string): Promise<UniqueCity[]> {
    const cities: UniqueCity[] = [];

    for (const [cityName, coords] of Object.entries(CITY_COORDINATES)) {
      if (!country || coords.country.toLowerCase() === country.toLowerCase()) {
        cities.push({
          city: cityName.charAt(0).toUpperCase() + cityName.slice(1),
          country: coords.country
        });
      }
    }

    return cities;
  }

  /**
   * 获取唯一国家列表
   */
  static async getUniqueCountries(apiKey: string, eventCategory?: string): Promise<UniqueCountry[]> {
    const countryCount: { [key: string]: number } = {};

    for (const coords of Object.values(CITY_COORDINATES)) {
      countryCount[coords.country] = (countryCount[coords.country] || 0) + 1;
    }

    return Object.entries(countryCount)
      .map(([country, count]) => ({
        country,
        event_count: count * 10 // 估算值
      }))
      .sort((a, b) => b.event_count - a.event_count);
  }

  /**
   * 获取唯一分类列表
   */
  static async getUniqueCategories(apiKey: string, city?: string): Promise<UniqueCategory[]> {
    return [
      { event_category: 'armed_conflict', event_count: 320 },
      { event_category: 'terrorism', event_count: 180 },
      { event_category: 'protests', event_count: 250 },
      { event_category: 'military', event_count: 150 },
      { event_category: 'political_violence', event_count: 120 },
      { event_category: 'civilian_violence', event_count: 90 }
    ];
  }
}
