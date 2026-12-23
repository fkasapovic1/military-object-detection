from report_training import MAP, MAP50, best_epoch, percent, read_history


def test_best_epoch_uses_map50_95(tmp_path):
    path = tmp_path / "results.csv"
    path.write_text(f"epoch,{MAP50},{MAP}\n1,0.5,0.30\n2,0.6,0.42\n3,0.7,0.41\n")
    assert best_epoch(read_history(path))["epoch"] == 2


def test_percent_uses_decimal_comma():
    assert percent(0.504) == "50,4"
    assert percent(1) == "100,0"
