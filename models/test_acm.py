from models.acm import AdaptiveContextMechanism


def test_cold_start_init():
    acm = AdaptiveContextMechanism(alpha=0.1)

    # Establish baseline cells for existing DevOps peer users
    acm.update_cell(subject_id="dev_user_01", object_id="server_prod_01", observed_freq=3.0, observed_hour=14.0)
    acm.update_cell(subject_id="dev_user_02", object_id="server_prod_01", observed_freq=5.0, observed_hour=16.0)

    role_map = {
        "dev_user_01": "DevOps_Eng",
        "dev_user_02": "DevOps_Eng",
    }

    # Cold start initialization for a brand new user in DevOps_Eng role
    new_user = "dev_user_new"
    acm.cold_start_init(new_subject_id=new_user, hr_role_cluster="DevOps_Eng", role_subject_map=role_map)

    # Verify that dev_user_new inherited centroid parameters from peers
    cell_key = (new_user, "server_prod_01")
    assert cell_key in acm.acm_store, "New user cell should be initialized"

    initialized_cell = acm.acm_store[cell_key]
    assert initialized_cell["mu_freq"] == 4.0  # Mean of 3.0 and 5.0
    assert initialized_cell["mu_time"] == 15.0  # Mean of 14.0 and 16.0
    print(f"[TEST PASSED] Cold Start Cell: {initialized_cell}")


def test_score_cell_in_vs_out_distribution():
    acm = AdaptiveContextMechanism(alpha=0.1)
    subject = "user_secops"
    target = "server_db_01"

    # Train cell state on normal business hours access (14:00, freq=2.0)
    for _ in range(10):
        acm.update_cell(subject, target, observed_freq=2.0, observed_hour=14.0)

    # 1. In-distribution test: Normal daytime access
    normal_score = acm.score_cell(subject, target, observed_freq=2.1, observed_hour=14.2)
    assert normal_score < 0.35, f"Normal observation score should be low (<0.35), got {normal_score}"

    # 2. Out-of-distribution test: 3:00 AM off-hours & 20x spike in frequency
    anomaly_score = acm.score_cell(subject, target, observed_freq=25.0, observed_hour=3.0)
    assert anomaly_score > 0.70, f"Anomalous observation score should be high (>0.70), got {anomaly_score}"

    print(f"[TEST PASSED] Normal Score: {normal_score} | Anomaly Score: {anomaly_score}")


def test_update_cell():
    acm = AdaptiveContextMechanism(alpha=0.2)
    subject = "user_sales"
    target = "repo_core_01"

    acm.update_cell(subject, target, observed_freq=1.0, observed_hour=10.0)

    initial_mu = acm.acm_store[(subject, target)]["mu_freq"]
    assert initial_mu == 1.0

    # Observe higher frequency stream
    acm.update_cell(subject, target, observed_freq=6.0, observed_hour=10.0)

    updated_mu = acm.acm_store[(subject, target)]["mu_freq"]
    # EMA check: 0.8 * 1.0 + 0.2 * 6.0 = 2.0
    assert abs(updated_mu - 2.0) < 0.001
    print(f"[TEST PASSED] Initial mu: {initial_mu} -> Updated mu: {updated_mu}")


if __name__ == "__main__":
    print("Running Living ACM Unit Tests...")
    test_cold_start_init()
    test_score_cell_in_vs_out_distribution()
    test_update_cell()
    print("=== ALL LIVING ACM UNIT TESTS PASSED! ===")
