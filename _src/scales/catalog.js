/* トップページ（index.html）での置き場所。register.js が、カード・オフライン用の一覧・サイトマップを作るときに使う。

   pages : slug → ['テーマ（先頭が主な置き場所）', '用途（先頭がカードの印）', 'カードだけに足す検索語']
   others: この生成器の外で作った既存ページのうち、「スコア・計算」に入れるもの
   moved : 1つにまとめていた旧ページ → 独立させた新しいページ（ピン留めと最近開いたものを引き継ぐ）

   テーマ: stroke acute epilepsy headache neuro dementia renal metabolic cardioresp digestive general nutrition medication
   用途  : calculation diagnosis treatment communication learning */
module.exports = {
  pages: {
    nihss_score: ['stroke neuro', 'calculation'],
    mrs_score: ['stroke neuro', 'calculation'],
    fisher_score: ['stroke headache', 'calculation'],
    toast_classification: ['stroke', 'diagnosis calculation'],
    rope_score: ['stroke cardioresp', 'calculation'],
    mtici_grade: ['stroke', 'calculation'],
    wfns_grade: ['stroke headache', 'calculation'],
    hunt_hess_grade: ['stroke headache', 'calculation'],
    hunt_kosnik_grade: ['stroke headache', 'calculation'],
    ucas_risk: ['stroke', 'calculation'],
    rtpa_checklist: ['stroke medication', 'treatment calculation'],
    bp_target: ['stroke cardioresp metabolic', 'treatment'],
    lipid_target: ['stroke metabolic', 'treatment'],

    gcs_score: ['acute neuro', 'calculation'],
    jcs_score: ['acute neuro', 'calculation'],
    aiueotips: ['acute neuro general', 'diagnosis'],
    cam_icu: ['acute dementia', 'calculation diagnosis'],
    rass_score: ['acute medication', 'calculation'],
    canadian_ct_head: ['acute neuro', 'calculation diagnosis'],
    rcast_score: ['acute neuro cardioresp', 'calculation'],
    gos_scale: ['acute neuro', 'calculation'],
    sofa_score: ['acute general', 'calculation'],
    sofa2_score: ['acute general', 'calculation'],
    qsofa_score: ['acute general', 'calculation'],
    gamma_calculator: ['acute medication', 'calculation treatment'],

    acd_score: ['epilepsy acute', 'calculation'],
    eeg_1020: ['epilepsy neuro', 'learning'],
    aed_level_reference: ['epilepsy medication', 'treatment'],
    se_algorithm: ['epilepsy acute medication', 'treatment'],

    mg_adl_score: ['neuro', 'calculation'],
    qmg_score: ['neuro', 'calculation'],
    mg_composite_score: ['neuro', 'calculation'],
    mgfa_classification: ['neuro', 'calculation'],
    mg_test_summary: ['neuro', 'diagnosis'],
    incat_disability: ['neuro', 'calculation'],
    mrc_sum_score: ['neuro', 'calculation'],
    egris_score: ['neuro acute', 'calculation'],
    megos_score: ['neuro', 'calculation'],
    megris_score: ['neuro acute', 'calculation'],
    alsfrsr_score: ['neuro nutrition', 'calculation'],
    yanagihara_score: ['neuro', 'calculation'],
    house_brackmann_grade: ['neuro', 'calculation'],
    sunnybrook_score: ['neuro', 'calculation'],
    mmt_grade: ['neuro', 'calculation'],

    edss_score: ['neuro', 'calculation'],
    aria_severity: ['dementia medication', 'calculation'],
    hbv_reactivation_flow: ['digestive medication', 'treatment'],
    csf_igg_index: ['neuro', 'calculation'],

    hoehn_yahr: ['neuro', 'calculation'],
    sara_score: ['neuro', 'calculation'],
    fab_score: ['dementia neuro', 'calculation'],
    barthel_index: ['nutrition stroke dementia', 'calculation'],
    iadl_lawton: ['nutrition dementia', 'calculation'],

    rcvs_tch_score: ['headache stroke', 'calculation diagnosis'],
    rcvs2_score: ['headache stroke', 'calculation diagnosis'],
    snnoop10: ['headache', 'diagnosis'],
    migraine_screener: ['headache', 'calculation diagnosis'],
    ottawa_sah_rule: ['headache stroke acute', 'calculation diagnosis'],
    sf_syncope_rule: ['cardioresp acute', 'calculation'],

    chads2_score: ['cardioresp stroke', 'calculation'],
    cha2ds2vasc_score: ['cardioresp stroke', 'calculation'],
    hasbled_score: ['cardioresp stroke medication', 'calculation'],
    wells_dvt_score: ['cardioresp acute', 'calculation diagnosis'],
    wells_pe_score: ['cardioresp acute', 'calculation diagnosis'],
    doac_dose_criteria: ['medication cardioresp stroke', 'treatment calculation'],

    renal_function: ['renal medication', 'calculation'],
    fena_calculator: ['renal', 'calculation diagnosis'],
    homa_index: ['metabolic', 'calculation'],
    cpi_index: ['metabolic', 'calculation'],
    igi_index: ['metabolic', 'calculation'],
    insensible_loss: ['renal nutrition', 'calculation'],
    ideal_body_weight: ['nutrition acute', 'calculation'],
    shimizu_tee: ['nutrition neuro', 'calculation'],

    wareki_converter: ['medication', 'calculation communication'],
    disability_grade_table: ['medication nutrition', 'communication']
  },
  others: ['abcd2_calculator', 'aspects_calculator', 'fazekas_calculator', 'news2_calculator', 'dex_calculator', 'nad_calculator',
    'select_score', 'cave_score', 'status_epilepticus_initial_calculator', 'antiepileptic_load_calculator', 'ivig_calculator',
    'levodopa_equivalent_calculator', 'daily_living_independence', 'bfcrs_calculator', 'hit6_calculator', 'midas_calculator',
    'mibs4_calculator', 'warfarin_dose_adjuster', 'calorie_protein_calculator', 'glim_nutrition', 'refeeding_risk'],
  moved: {
    wells_vte: 'wells_dvt_score', infusion_check: 'gamma_calculator', glucose_indices: 'homa_index',
    head_trauma_record: 'canadian_ct_head', doac_review: 'doac_dose_criteria', aneurysm_record: 'ucas_risk'
  },
  /* 既存ページの先頭に出す案内。[見出し, リンク先（空白区切り）, 以前の #tool-N → リンク先]
     見出し：T=一緒に使うもの、R=経過記録のページから採点へ、N=計算を新しいページへ移したもの */
  links: {
    aki: ['T', 'fena_calculator renal_function', {17: 'fena_calculator'}],
    calorie_protein_calculator: ['T', 'shimizu_tee alsfrsr_score ideal_body_weight insensible_loss', {3: 'shimizu_tee', 32: 'ideal_body_weight'}],
    consciousness: ['T', 'jcs_score gcs_score aiueotips', {8: 'aiueotips'}],
    eeg_report_writer: ['T', 'eeg_1020', {6: 'eeg_1020'}],
    gait_ataxia: ['T', 'sara_score', {24: 'sara_score'}],
    headache: ['T', 'snnoop10 ottawa_sah_rule rcvs_tch_score rcvs2_score migraine_screener hit6_calculator midas_calculator', {22: 'snnoop10', 35: 'migraine_screener'}],
    hypoactive_delirium: ['T', 'cam_icu rass_score', {11: 'cam_icu'}],
    neuro_exam_helper: ['T', 'gcs_score jcs_score nihss_score mmt_grade mrc_sum_score incat_disability', {2: 'mrc_sum_score'}],
    periop_antithrombotic_consult: ['T', 'chads2_score cha2ds2vasc_score hasbled_score renal_function doac_dose_criteria', {4: 'chads2_score'}],
    post_cardiac_arrest_prognosis: ['T', 'rcast_score gos_scale gcs_score', {19: 'rcast_score'}],
    referral_helper: ['T', 'barthel_index iadl_lawton fab_score wareki_converter', {10: 'barthel_index', 16: 'fab_score', 34: 'wareki_converter'}],
    status_epilepticus_initial_calculator: ['T', 'se_algorithm acd_score aed_level_reference', {7: 'acd_score'}],
    stroke_ic_note: ['T', 'nihss_score mrs_score toast_classification rope_score bp_target lipid_target', {23: 'toast_classification', 36: 'bp_target'}],
    stroke_reperfusion: ['T', 'nihss_score rtpa_checklist aspects_calculator mtici_grade mrs_score', {28: 'rtpa_checklist'}],
    syncope: ['T', 'sf_syncope_rule', {31: 'sf_syncope_rule'}],
    facial_palsy_assessment: ['T', 'yanagihara_score house_brackmann_grade sunnybrook_score'],
    antiepileptic_load_calculator: ['T', 'aed_level_reference'],

    stroke_followup: ['R', 'nihss_score mrs_score'],
    mg_followup: ['R', 'mg_adl_score qmg_score mg_composite_score mgfa_classification mg_test_summary'],
    aria_followup: ['R', 'aria_severity'],
    ms_followup: ['R', 'edss_score'],
    gbs_assessment: ['R', 'egris_score megos_score megris_score mrc_sum_score incat_disability'],
    sah_initial: ['R', 'wfns_grade hunt_hess_grade hunt_kosnik_grade fisher_score gcs_score'],
    pd_followup: ['R', 'hoehn_yahr levodopa_equivalent_calculator'],
    sofa_handoff: ['R', 'sofa_score sofa2_score qsofa_score news2_calculator'],
    hbv_monitoring: ['R', 'hbv_reactivation_flow'],
    disability_certificate: ['R', 'disability_grade_table mmt_grade'],

    wells_vte: ['N', 'wells_dvt_score wells_pe_score'],
    infusion_check: ['N', 'gamma_calculator'],
    glucose_indices: ['N', 'homa_index cpi_index igi_index'],
    head_trauma_record: ['N', 'canadian_ct_head gcs_score'],
    doac_review: ['N', 'doac_dose_criteria renal_function'],
    aneurysm_record: ['N', 'ucas_risk']
  }
};
