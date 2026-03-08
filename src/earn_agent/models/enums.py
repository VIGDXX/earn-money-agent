from enum import StrEnum


class DataSourceType(StrEnum):
    HACKER_NEWS = "hacker_news"
    GITHUB_TRENDING = "github_trending"
    GOOGLE_TRENDS = "google_trends"
    REDDIT = "reddit"
    PRODUCTHUNT = "producthunt"
    TWITTER = "twitter"
    AMAZON = "amazon"
    WECHAT_INDEX = "wechat_index"
    DOUYIN = "douyin"
    XIAOHONGSHU = "xiaohongshu"
    TAOBAO_PDD = "taobao_pdd"
    BAIDU_INDEX = "baidu_index"
    INDIEHACKER = "indiehacker"


class OpportunityCategory(StrEnum):
    SAAS_TOOL = "saas_tool"
    CONTENT_CREATION = "content_creation"
    ECOMMERCE = "ecommerce"
    FREELANCE_SERVICE = "freelance_service"
    DIGITAL_PRODUCT = "digital_product"
    AFFILIATE = "affiliate"
    CONSULTING = "consulting"
    AUTOMATION = "automation"
    AI_APPLICATION = "ai_application"
    OTHER = "other"


class Urgency(StrEnum):
    IMMEDIATE = "immediate"
    THIS_WEEK = "this_week"
    THIS_MONTH = "this_month"
    LONG_TERM = "long_term"


class TrendDirection(StrEnum):
    RISING = "rising"
    STABLE = "stable"
    DECLINING = "declining"
    EXPLOSIVE = "explosive"
