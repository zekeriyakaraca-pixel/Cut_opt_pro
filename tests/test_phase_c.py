"""tests/test_phase_c.py — Phase C Backend Test Runner"""

import sys
sys.path.insert(0, '.')

def test_all_phase_c():
    """Run all Phase C backend tests"""

    print("=" * 60)
    print("PHASE C BACKEND TEST SUITE")
    print("=" * 60)

    total_tests = 0
    passed_tests = 0

    # C1: Search & Filtering
    print("\n[C1] Search & Filtering Tests...")
    try:
        from frontend.widgets.search_bar import SearchBar
        assert SearchBar is not None
        passed_tests += 1
        total_tests += 1
        print("  OK SearchBar import test passed")
    except Exception as e:
        total_tests += 1
        print(f"  FAIL SearchBar import test failed: {e}")

    # C2: Dashboard & Statistics
    print("\n[C2] Dashboard & Statistics Tests...")
    try:
        from tests.test_stats_service import (
            test_stats_service_import,
            test_profil_dagilimi,
            test_istatistik_hesaplama
        )

        test_stats_service_import()
        passed_tests += 1
        total_tests += 1
        print("  OK StatsService import test passed")

        test_profil_dagilimi()
        passed_tests += 1
        total_tests += 1
        print("  OK Profil distribution test passed")

        test_istatistik_hesaplama()
        passed_tests += 1
        total_tests += 1
        print("  OK Statistics calculation test passed")

    except Exception as e:
        total_tests += 1
        print(f"  FAIL StatsService test failed: {e}")

    # C3: Cost Tracking
    print("\n[C3] Cost Tracking Tests...")
    try:
        from tests.test_cost_service import (
            test_cost_service_import,
            test_stok_maliyet_hesaplama,
            test_kar_marji
        )

        test_cost_service_import()
        passed_tests += 1
        total_tests += 1
        print("  OK CostService import test passed")

        test_stok_maliyet_hesaplama()
        passed_tests += 1
        total_tests += 1
        print("  OK Stock cost calculation test passed")

        test_kar_marji()
        passed_tests += 1
        total_tests += 1
        print("  OK Profit margin test passed")

    except Exception as e:
        total_tests += 1
        print(f"  FAIL CostService test failed: {e}")

    # C4: Batch Operations
    print("\n[C4] Batch Operations Tests...")
    try:
        from tests.test_batch_service import (
            test_batch_service_import,
            test_csv_okuma,
            test_bulk_delete
        )

        test_batch_service_import()
        passed_tests += 1
        total_tests += 1
        print("  OK BatchService import test passed")

        test_csv_okuma()
        passed_tests += 1
        total_tests += 1
        print("  OK CSV reading test passed")

        test_bulk_delete()
        passed_tests += 1
        total_tests += 1
        print("  OK Bulk delete test passed")

    except Exception as e:
        total_tests += 1
        print(f"  FAIL BatchService test failed: {e}")

    # Signal Integration Tests
    print("\n[Signal Integration] Tests...")
    try:
        from frontend.state.signals import get_signals
        signals = get_signals()

        # Check Phase C signals exist
        assert hasattr(signals, 'arama_degisti')
        assert hasattr(signals, 'filtre_degisti')
        assert hasattr(signals, 'istatistik_guncellendi')
        assert hasattr(signals, 'maliyet_guncellendi')
        assert hasattr(signals, 'toplu_islem_ilerleme')
        assert hasattr(signals, 'toplu_islem_tamamlandi')

        passed_tests += 1
        total_tests += 1
        print("  OK All Phase C signals registered")

    except Exception as e:
        total_tests += 1
        print(f"  FAIL Signal integration test failed: {e}")

    # Controller Integration Tests
    print("\n[Controller Integration] Tests...")
    try:
        from controllers.stok_controller import StokController
        from controllers.parca_controller import ParcaController
        import inspect

        # Check StokController has new parameters
        stok_sig = inspect.signature(StokController.stok_listesi_al)
        assert 'arama' in stok_sig.parameters
        assert 'siralama' in stok_sig.parameters
        assert 'siralama_yon' in stok_sig.parameters

        passed_tests += 1
        total_tests += 1
        print("  OK StokController extended with search parameters")

        # Check ParcaController has new parameters
        parca_sig = inspect.signature(ParcaController.parca_listesi_al)
        assert 'arama' in parca_sig.parameters
        assert 'siralama' in parca_sig.parameters
        assert 'siralama_yon' in parca_sig.parameters

        passed_tests += 1
        total_tests += 1
        print("  OK ParcaController extended with search parameters")

    except Exception as e:
        total_tests += 2
        print(f"  FAIL Controller integration test failed: {e}")

    # Summary
    print("\n" + "=" * 60)
    print(f"PHASE C TEST RESULTS: {passed_tests}/{total_tests} tests passed")
    print("=" * 60)

    if passed_tests == total_tests:
        print("\n[PASS] ALL PHASE C BACKEND TESTS PASSED!")
        return True
    else:
        print(f"\n[FAIL] {total_tests - passed_tests} test(s) failed")
        return False

if __name__ == "__main__":
    success = test_all_phase_c()
    sys.exit(0 if success else 1)
