import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app import models, schemas, crud
from app.services.campaign import CampaignManager
from app.services.llm_analysis import CampaignValidator

# Create in-memory SQLite database for testing
DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_create_and_get_setting(db_session):
    crud.save_setting(db_session, "openai_api_key", "test_key_123")
    setting = crud.get_setting(db_session, "openai_api_key")
    assert setting is not None
    assert setting.value == "test_key_123"

def test_campaign_creation_and_retrieval(db_session):
    campaign_in = schemas.CampaignCreate(
        name="TikTok Rewards Campaign",
        brief_text="Must include hashtag #rewards and mention brand ScrollStop.",
        required_hashtags="#rewards, #automation",
        brand_mentions="ScrollStop",
        min_duration=15.0,
        max_duration=60.0
    )
    db_campaign = crud.create_campaign(db_session, campaign_in)
    assert db_campaign.id is not None
    assert db_campaign.name == "TikTok Rewards Campaign"

    campaigns_list = crud.get_campaigns(db_session)
    assert len(campaigns_list) == 1

def test_campaign_rule_validation():
    # Setup test rules
    rules = {
        "min_duration": 15.0,
        "max_duration": 60.0,
        "required_hashtags": ["#rewards", "#tiktok"],
        "brand_mentions": ["ScrollStop"],
        "required_captions": ["AI Studio"]
    }

    # Case 1: Compliant clip
    clip_ok = {
        "duration": 30.0,
        "hashtags": "#rewards #tiktok #viral",
        "title": "Local ScrollStop AI Studio is amazing!",
        "tiktok_caption": "Checkout this new local AI Studio tool",
        "instagram_caption": "Reels preview",
        "youtube_shorts_title": "AI Clips"
    }
    warnings = CampaignValidator.validate_clip(clip_ok, "I am talking about ScrollStop AI Studio here.", rules)
    assert len(warnings) == 0

    # Case 2: Non-compliant clip (duration too short, missing hashtag, missing brand mention)
    clip_bad = {
        "duration": 10.0,
        "hashtags": "#viral",
        "title": "Clipping is easy!",
        "tiktok_caption": "Autoclip tool",
        "instagram_caption": "Insta",
        "youtube_shorts_title": "Shorts"
    }
    warnings_bad = CampaignValidator.validate_clip(clip_bad, "Just some talking here.", rules)
    assert len(warnings_bad) > 0
    # Should flag duration limit
    assert any("Duration" in w for w in warnings_bad)
    # Should flag missing hashtag
    assert any("hashtag: #rewards" in w for w in warnings_bad)
    # Should flag missing brand mention
    assert any("brand mention: 'ScrollStop'" in w for w in warnings_bad)
