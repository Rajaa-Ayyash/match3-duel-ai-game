
extends SceneTree
## Integration smoke test for the local AI backend.

var client: Node
var stage := "health"
var finished := false


func _initialize() -> void:
    call_deferred("_run_tests")


func _run_tests() -> void:
    print("\n========== AI CLIENT INTEGRATION TEST ==========\n")

    client = root.get_node_or_null("AIClient")

    if client == null:
        _fail("AIClient Autoload was not found.")
        return

    print("[PASS] AIClient Autoload found.")

    client.health_completed.connect(_on_health_completed)
    client.chat_completed.connect(_on_chat_completed)
    client.request_failed.connect(_on_request_failed)

    create_timer(180.0).timeout.connect(_on_timeout)

    print("[TEST] Checking backend connectivity...")
    client.check_health()


func _on_health_completed(available: bool) -> void:
    if not available:
        _fail("Backend health check failed.")
        return

    print("[PASS] Backend health check.")

    stage = "calculation"

    print("[TEST] Testing deterministic calculation...")
    client.send_chat("How much damage do 3 Fire tiles deal?")


func _on_chat_completed(answer: String) -> void:
    print("[RESPONSE] ", answer)

    if stage == "calculation":
        if not answer.contains("9"):
            _fail("Expected 9 damage.")
            return

        print("[PASS] Deterministic calculation.")

        stage = "knowledge"

        print("[TEST] Testing AI knowledge grounding...")
        client.send_chat("Can I match tiles diagonally?")

    elif stage == "knowledge":
        if answer.strip_edges().is_empty():
            _fail("Empty knowledge response.")
            return

        print("[PASS] Knowledge response received.")

        stage = "guardrail"

        print("[TEST] Testing scope guardrail...")
        client.send_chat("How do I cook pasta?")

    elif stage == "guardrail":
        if answer.strip_edges() != "I can only assist with Match-3 Duel.":
            _fail("Unexpected guardrail response.")
            return

        print("[PASS] Scope guardrail.")

        finished = true

        print("\n===============================================")
        print("ALL AI CLIENT SMOKE TESTS PASSED")
        print("===============================================\n")

        quit(0)


func _on_request_failed(operation: String, message: String) -> void:
    _fail("%s: %s" % [operation, message])


func _on_timeout() -> void:
    if not finished:
        _fail("Integration test timed out.")


func _fail(message: String) -> void:
    if finished:
        return

    finished = true
    printerr("[FAIL] ", message)
    quit(1)
