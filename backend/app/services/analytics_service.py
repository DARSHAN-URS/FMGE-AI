from sqlalchemy.orm import Session
from sqlalchemy import func
from ..models import EligibilityRequest, EligibilityResult

def get_eligibility_analytics_report(db: Session) -> dict:
    """
    Computes analytics statistics on eligibility checker submissions.
    """
    # Total checks started
    started_count = db.query(EligibilityRequest).count()
    
    # Checks completed
    completed_count = db.query(EligibilityRequest).filter(EligibilityRequest.status == "completed").count()
    
    # Drop-off rate (approximate count of incomplete checks)
    drop_off_count = started_count - completed_count
    drop_off_percentage = (drop_off_count / started_count * 100) if started_count > 0 else 0
    
    # Average score
    avg_score_res = db.query(func.avg(EligibilityResult.overall_score)).scalar()
    avg_score = round(float(avg_score_res), 1) if avg_score_res is not None else 0.0
    
    # Preferred countries distribution
    country_stats = db.query(
        EligibilityRequest.preferred_country,
        func.count(EligibilityRequest.id)
    ).group_by(EligibilityRequest.preferred_country).all()
    
    most_selected_countries = {country: count for country, count in country_stats}
    
    # Sort country counts descending
    sorted_countries = dict(sorted(most_selected_countries.items(), key=lambda item: item[1], reverse=True))

    # Real persisted check distribution
    step_metrics = {
        "step_1_started": started_count,
        "step_2_completed": completed_count,
    }

    return {
        "total_checks_started": started_count,
        "total_checks_completed": completed_count,
        "average_eligibility_score": avg_score,
        "drop_off_metrics": {
            "incomplete_count": drop_off_count,
            "drop_off_percentage": round(drop_off_percentage, 1),
            "step_distribution": step_metrics
        },
        "most_selected_countries": sorted_countries
    }
