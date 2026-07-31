from app.schemas import Box, Detection
from app.services.models import is_plausible_plate, plate_candidate_score, select_closest_plate, select_ocr_candidate
from app.services.ph_plate import PlatePattern, process_philippine_plate


def test_exact_four_wheel_plate_is_unchanged():
    result = process_philippine_plate("ABC1234", .9)
    assert result.is_valid and result.final_text == "ABC1234"
    assert result.matched_pattern == "four_wheeled_modern"
    assert not result.was_corrected


def test_exact_motorcycle_or_legacy_plate_is_unchanged():
    result = process_philippine_plate("ABC123", .9)
    assert result.is_valid and result.final_text == "ABC123"
    assert result.matched_pattern == "motorcycle_or_legacy_private"


def test_separators_and_case_are_normalized_without_character_correction():
    result = process_philippine_plate(" abc-1234 ", 90)
    assert result.raw_text == " abc-1234 "
    assert result.normalized_text == "ABC1234"
    assert result.final_text == "ABC1234"
    assert result.ocr_confidence == .9
    assert not result.was_corrected


def test_position_aware_corrections_are_recorded_with_zero_based_positions():
    result = process_philippine_plate("A8C12S4", .9)
    assert result.final_text == "ABC1254"
    assert result.was_corrected and result.correction_count == 2
    assert result.corrections == [
        {"position": 1, "original": "8", "replacement": "B", "expected_type": "letter"},
        {"position": 5, "original": "S", "replacement": "5", "expected_type": "digit"},
    ]


def test_too_many_corrections_are_rejected_unless_limit_is_raised():
    rejected = process_philippine_plate("A8CIZS4", .9)
    accepted = process_philippine_plate("A8CIZS4", .9, max_corrections=4)
    assert rejected.rejection_reason == "TOO_MANY_CORRECTIONS" and rejected.final_text is None
    assert accepted.final_text == "ABC1254" and accepted.correction_count == 4


def test_digit_position_corrections():
    assert process_philippine_plate("ABC12O4", .9).final_text == "ABC1204"
    assert process_philippine_plate("ABC12Q4", .9).final_text == "ABC1204"
    assert process_philippine_plate("ABC1B34", .9).final_text == "ABC1834"


def test_unsupported_lengths_and_unknown_internal_character_are_rejected():
    for value in ("AB1234", "ABCD1234", "ABC12#4", "ABC12345"):
        result = process_philippine_plate(value, .9)
        assert not result.is_valid and result.final_text is None
        assert result.rejection_reason == "INVALID_PLATE_FORMAT"


def test_low_confidence_empty_and_missing_text_are_not_confirmed():
    low = process_philippine_plate("ABC1234", .49)
    assert low.rejection_reason == "LOW_OCR_CONFIDENCE" and low.final_text is None
    assert process_philippine_plate("", .9).rejection_reason == "UNREADABLE_PLATE"
    assert process_philippine_plate(None, .9).rejection_reason == "UNREADABLE_PLATE"


def test_low_confidence_can_be_explicitly_allowed():
    result = process_philippine_plate("ABC1234", .2, allow_low_confidence=True)
    assert result.is_valid and result.final_text == "ABC1234"


def test_ocr_candidate_scoring_prefers_an_exact_valid_plate():
    text, confidence = select_ocr_candidate([
        {"text": "A8C1234", "confidence": .99},
        {"text": "ABC1234", "confidence": .82},
        {"text": "NOTAPLATE", "confidence": 1.0},
    ])
    assert text == "ABC1234"
    assert confidence == .82


def test_equally_scored_different_candidates_are_ambiguous():
    result = process_philippine_plate(
        "01",
        .9,
        supported_patterns=[PlatePattern("letter_digit", "LN"), PlatePattern("digit_letter", "NL")],
    )
    assert result.is_ambiguous and not result.is_valid
    assert result.final_text is None and result.rejection_reason == "AMBIGUOUS_PLATE"


def detection(box, confidence=.8, class_name="plate"):
    return Detection(
        class_id=0,
        class_name=class_name,
        confidence=confidence,
        bounding_box=Box(x1=box[0], y1=box[1], x2=box[2], y2=box[3]),
        image_width=1000,
        image_height=800,
    )


def test_candidate_ranking_balances_confidence_shape_and_visible_area():
    strong_plate = detection((100, 100, 220, 140), .88)
    larger_weak_plate = detection((500, 400, 730, 490), .45)
    assert plate_candidate_score(strong_plate) > plate_candidate_score(larger_weak_plate)
    assert select_closest_plate([larger_weak_plate, strong_plate]) is strong_plate


def test_vertical_signs_and_extreme_banners_are_rejected():
    vertical_sign = detection((100, 100, 150, 300), .99)
    wide_banner = detection((100, 100, 900, 150), .99)
    assert not is_plausible_plate(vertical_sign)
    assert not is_plausible_plate(wide_banner)
    assert select_closest_plate([vertical_sign, wide_banner]) is None


def test_plausible_plate_is_kept_when_sign_candidate_is_more_confident():
    vertical_sign = detection((100, 100, 150, 300), .99)
    plausible_plate = detection((500, 400, 700, 470), .62)
    assert is_plausible_plate(plausible_plate)
    assert select_closest_plate([vertical_sign, plausible_plate]) is plausible_plate


def test_near_square_motorcycle_plate_is_not_rejected():
    motorcycle_plate = detection((242, 252, 326, 325), .91)
    vertical_sign = detection((100, 100, 150, 300), .99)
    assert is_plausible_plate(motorcycle_plate)
    assert select_closest_plate([vertical_sign, motorcycle_plate]) is motorcycle_plate
