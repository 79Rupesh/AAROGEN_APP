import 'package:material_ui/material_ui.dart';

import '../auth/session_controller.dart';
import '../../core/api_client.dart';

class PatientInvoice {
  const PatientInvoice({
    required this.id,
    required this.laboratoryId,
    required this.orderNumber,
    required this.laboratoryName,
    required this.total,
    required this.paid,
    required this.due,
    this.cancellationReason,
  });

  final String id;
  final String laboratoryId;
  final String orderNumber;
  final String laboratoryName;
  final String total;
  final String paid;
  final String due;
  final String? cancellationReason;

  double get dueAmount => double.tryParse(due) ?? 0;
  double get paidAmount => double.tryParse(paid) ?? 0;

  factory PatientInvoice.fromJson(Map<String, Object?> json) => PatientInvoice(
        id: '${json['id'] ?? ''}',
        laboratoryId: '${json['tenant_id'] ?? ''}',
        orderNumber: '${json['order_number'] ?? ''}',
        laboratoryName: '${json['laboratory_name'] ?? ''}',
        total: '${json['total'] ?? '0.00'}',
        paid: '${json['paid'] ?? '0.00'}',
        due: '${json['due'] ?? '0.00'}',
        cancellationReason: json['cancellation_reason'] as String?,
      );
}

class PaymentOrderRecord {
  const PaymentOrderRecord({
    required this.id,
    required this.laboratoryId,
    required this.invoiceId,
    required this.orderNumber,
    required this.laboratoryName,
    required this.amount,
    required this.status,
    required this.providerOrderRef,
    this.providerTxRef,
  });

  final String id;
  final String laboratoryId;
  final String invoiceId;
  final String orderNumber;
  final String laboratoryName;
  final String amount;
  final String status;
  final String providerOrderRef;
  final String? providerTxRef;

  bool get isPending =>
      status == 'CREATED' || status == 'PENDING' || status == 'AUTHORIZED';
  bool get isRefundable =>
      status == 'CAPTURED' || status == 'PARTIALLY_REFUNDED';

  factory PaymentOrderRecord.fromJson(Map<String, Object?> json) =>
      PaymentOrderRecord(
        id: '${json['id'] ?? ''}',
        laboratoryId: '${json['tenant_id'] ?? ''}',
        invoiceId: '${json['invoice_id'] ?? ''}',
        orderNumber: '${json['order_number'] ?? ''}',
        laboratoryName: '${json['laboratory_name'] ?? ''}',
        amount: '${json['amount'] ?? '0.00'}',
        status: '${json['status'] ?? ''}',
        providerOrderRef: '${json['provider_order_ref'] ?? ''}',
        providerTxRef: json['provider_tx_ref'] as String?,
      );
}

class RefundRecord {
  const RefundRecord({
    required this.id,
    required this.invoiceId,
    required this.paymentOrderId,
    required this.orderNumber,
    required this.amount,
    required this.reason,
    required this.status,
    this.decisionNote,
  });

  final String id;
  final String invoiceId;
  final String paymentOrderId;
  final String orderNumber;
  final String amount;
  final String reason;
  final String status;
  final String? decisionNote;

  factory RefundRecord.fromJson(Map<String, Object?> json) => RefundRecord(
        id: '${json['id'] ?? ''}',
        invoiceId: '${json['invoice_id'] ?? ''}',
        paymentOrderId: '${json['payment_order_id'] ?? ''}',
        orderNumber: '${json['order_number'] ?? ''}',
        amount: '${json['amount'] ?? '0.00'}',
        reason: '${json['reason'] ?? ''}',
        status: '${json['status'] ?? ''}',
        decisionNote: json['decision_note'] as String?,
      );
}

class VerifiedReceipt {
  const VerifiedReceipt({
    required this.receiptRef,
    required this.laboratoryName,
    required this.currency,
    required this.total,
    required this.confirmedPaid,
    required this.status,
    this.confirmedRefunded = '0.00',
    this.netPaid = '0.00',
    this.outstandingDue = '0.00',
    this.payments = const [],
  });

  final String receiptRef;
  final String laboratoryName;
  final String currency;
  final String total;
  final String confirmedPaid;
  final String status;
  final String confirmedRefunded;
  final String netPaid;
  final String outstandingDue;
  final List<Map<String, Object?>> payments;

  factory VerifiedReceipt.fromJson(Map<String, Object?> json) => VerifiedReceipt(
        receiptRef: '${json['receipt_ref'] ?? ''}',
        laboratoryName: '${json['laboratory_name'] ?? ''}',
        currency: '${json['currency'] ?? 'INR'}',
        total: '${json['original_total'] ?? json['total'] ?? '0.00'}',
        confirmedPaid: '${json['confirmed_paid'] ?? '0.00'}',
        status: '${json['status'] ?? ''}',
        confirmedRefunded: '${json['confirmed_refunded'] ?? '0.00'}',
        netPaid: '${json['net_paid'] ?? json['confirmed_paid'] ?? '0.00'}',
        outstandingDue: '${json['outstanding_due'] ?? '0.00'}',
        payments: (json['payments'] as List?)
                ?.whereType<Map>()
                .map((e) => Map<String, Object?>.from(e))
                .toList() ??
            const [],
      );
}

class FinanceRepository {
  FinanceRepository(this.api, this.token, {this.session});
  final ApiClient api;
  final String token;
  final SessionController? session;

  Future<Object?> _send(
    String method,
    String path, {
    Map<String, String>? query,
    JsonMap? json,
  }) {
    final activeSession = session;
    if (activeSession != null) {
      return activeSession.request(method, path, query: query, json: json);
    }
    return api.request(
      method,
      path,
      accessToken: token,
      query: query,
      json: json,
    );
  }

  Future<List<PatientInvoice>> listBills() async {
    final res = await _send('GET', '/patients/me/bills');
    if (res is! List) return const [];
    return res
        .whereType<Map>()
        .map((e) => PatientInvoice.fromJson(Map<String, Object?>.from(e)))
        .toList();
  }

  Future<List<PaymentOrderRecord>> listPaymentOrders() async {
    final res = await _send('GET', '/finance/patients/me/payment-orders');
    if (res is! List) return const [];
    return res
        .whereType<Map>()
        .map((e) => PaymentOrderRecord.fromJson(Map<String, Object?>.from(e)))
        .toList();
  }

  Future<List<RefundRecord>> listRefunds() async {
    final res = await _send('GET', '/finance/patients/me/refunds');
    if (res is! List) return const [];
    return res
        .whereType<Map>()
        .map((e) => RefundRecord.fromJson(Map<String, Object?>.from(e)))
        .toList();
  }

  Future<Map<String, Object?>> createPaymentOrder(
    PatientInvoice invoice,
    String idempotencyKey,
  ) async {
    final po = await _send(
      'POST',
      '/finance/invoices/${invoice.id}/payment-orders',
      json: {
        'idempotency_key': idempotencyKey,
        'laboratory_id': invoice.laboratoryId,
      },
    );
    if (po is! Map || po['id'] == null) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    return Map<String, Object?>.from(po);
  }

  Future<String> verifyPaymentOrder(
    String orderId,
    String laboratoryId,
    String simulatedOutcome,
  ) async {
    final verified = await _send(
      'POST',
      '/finance/payment-orders/$orderId/verify',
      query: {'laboratory_id': laboratoryId},
      json: {'simulated_outcome': simulatedOutcome},
    );
    if (verified is! Map || verified['status'] == null) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    return '${verified['status']}';
  }

  Future<String> runSyntheticCheckout(
    PatientInvoice invoice,
    String idempotencyKey, {
    String simulatedOutcome = 'CAPTURED',
  }) async {
    final po = await createPaymentOrder(invoice, idempotencyKey);
    return verifyPaymentOrder('${po['id']}', invoice.laboratoryId, simulatedOutcome);
  }

  Future<Map<String, Object?>> requestRefund({
    required String invoiceId,
    required String laboratoryId,
    required String paymentOrderId,
    required String amount,
    required String reason,
    required String idempotencyKey,
  }) async {
    final res = await _send(
      'POST',
      '/finance/patients/me/invoices/$invoiceId/refunds',
      query: {'laboratory_id': laboratoryId},
      json: {
        'idempotency_key': idempotencyKey,
        'payment_order_id': paymentOrderId,
        'amount': amount,
        'reason': reason,
      },
    );
    if (res is! Map || res['id'] == null) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    return Map<String, Object?>.from(res);
  }

  Future<VerifiedReceipt> fetchReceipt(PatientInvoice invoice) async {
    final res = await _send(
      'GET',
      '/finance/invoices/${invoice.id}/receipt',
      query: {'laboratory_id': invoice.laboratoryId},
    );
    if (res is! Map) throw const ApiFailure(ApiProblem.invalidResponse);
    return VerifiedReceipt.fromJson(Map<String, Object?>.from(res));
  }
}

class PatientFinanceView extends StatefulWidget {
  const PatientFinanceView({super.key, required this.repository});
  final FinanceRepository repository;

  @override
  State<PatientFinanceView> createState() => _PatientFinanceViewState();
}

class _PatientFinanceViewState extends State<PatientFinanceView> {
  FinanceRepository get _repo => widget.repository;
  List<PatientInvoice> _bills = const [];
  List<PaymentOrderRecord> _paymentOrders = const [];
  List<RefundRecord> _refunds = const [];
  VerifiedReceipt? _receipt;
  bool _loading = true;
  int _loadEpoch = 0;
  String? _busyId;
  String? _message;
  String? _error;
  String _selectedOutcome = 'CAPTURED';

  final Map<String, String> _attemptKeys = {};
  final Map<String, String> _refundKeys = {};
  final TextEditingController _refundAmountCtrl = TextEditingController();
  final TextEditingController _refundReasonCtrl = TextEditingController();
  PaymentOrderRecord? _refundTarget;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _refundAmountCtrl.dispose();
    _refundReasonCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final epoch = ++_loadEpoch;
    setState(() {
      _loading = true;
      _error = null;
      _receipt = null;
    });
    try {
      final results = await Future.wait([
        _repo.listBills(),
        _repo.listPaymentOrders(),
        _repo.listRefunds(),
      ]);
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _bills = results[0] as List<PatientInvoice>;
        _paymentOrders = results[1] as List<PaymentOrderRecord>;
        _refunds = results[2] as List<RefundRecord>;
        _loading = false;
      });
    } catch (e) {
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _bills = const [];
        _paymentOrders = const [];
        _refunds = const [];
        _refundTarget = null;
        _error = 'Unable to refresh billing. Check your connection and retry.';
        _loading = false;
      });
    }
  }

  @override
  void didUpdateWidget(covariant PatientFinanceView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.repository != widget.repository) {
      _bills = const [];
      _paymentOrders = const [];
      _refunds = const [];
      _receipt = null;
      _busyId = null;
      _selectedOutcome = 'CAPTURED';
      _refundTarget = null;
      _attemptKeys.clear();
      _refundKeys.clear();
      _refundAmountCtrl.clear();
      _refundReasonCtrl.clear();
      _message = null;
      _error = null;
      _load();
    }
  }

  Future<void> _pay(PatientInvoice bill) async {
    if (_busyId != null) return;
    final epoch = _loadEpoch;
    setState(() {
      _busyId = bill.id;
      _error = null;
      _message = null;
    });
    try {
      PaymentOrderRecord? pendingOrder;
      for (final po in _paymentOrders) {
        if (po.invoiceId == bill.id &&
            po.isPending) {
          pendingOrder = po;
          break;
        }
      }
      if (pendingOrder == null) {
        final latestOrders = await _repo.listPaymentOrders();
        if (!mounted || epoch != _loadEpoch) return;
        for (final po in latestOrders) {
          if (po.invoiceId == bill.id &&
              po.isPending) {
            pendingOrder = po;
            break;
          }
        }
      }
      final String status;
      if (pendingOrder != null) {
        status = await _repo.verifyPaymentOrder(
          pendingOrder.id,
          pendingOrder.laboratoryId,
          _selectedOutcome,
        );
      } else {
        final ikey = _attemptKeys.putIfAbsent(
          bill.id,
          () => 'mob-${bill.id}-${DateTime.now().millisecondsSinceEpoch}',
        );
        final created = await _repo.createPaymentOrder(bill, ikey);
        if (!mounted || epoch != _loadEpoch) return;
        status = await _repo.verifyPaymentOrder(
          '${created['id']}', bill.laboratoryId, _selectedOutcome,
        );
      }
      if (!mounted || epoch != _loadEpoch) return;
      if (const {'CAPTURED', 'EXPIRED', 'FAILED'}.contains(status)) {
        _attemptKeys.remove(bill.id);
      }
      setState(() {
        _message = 'TEST ONLY: $status';
        _busyId = null;
      });
      await _load();
    } catch (e) {
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _error = '$e';
        _busyId = null;
      });
    }
  }

  Future<void> _recoverOrder(PaymentOrderRecord order, String outcome) async {
    if (_busyId != null) return;
    final epoch = _loadEpoch;
    setState(() {
      _busyId = order.id;
      _error = null;
      _message = null;
    });
    try {
      final status = await _repo.verifyPaymentOrder(
        order.id,
        order.laboratoryId,
        outcome,
      );
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _message = 'TEST ONLY: $status';
        _busyId = null;
      });
      await _load();
    } catch (e) {
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _error = '$e';
        _busyId = null;
      });
    }
  }

  Future<void> _submitRefund() async {
    final target = _refundTarget;
    if (target == null || _busyId != null) return;
    final epoch = _loadEpoch;
    final amt = _refundAmountCtrl.text.trim();
    final rsn = _refundReasonCtrl.text.trim();
    if (amt.isEmpty || rsn.length < 5) {
      setState(() {
        _error = 'Enter a valid amount and reason (min 5 characters).';
      });
      return;
    }
    setState(() {
      _busyId = target.id;
      _error = null;
      _message = null;
    });
    try {
      final ikey = _refundKeys.putIfAbsent(
        target.id,
        () => 'mrf-${target.id}-${DateTime.now().millisecondsSinceEpoch}',
      );
      final res = await _repo.requestRefund(
        invoiceId: target.invoiceId,
        laboratoryId: target.laboratoryId,
        paymentOrderId: target.id,
        amount: amt,
        reason: rsn,
        idempotencyKey: ikey,
      );
      if (!mounted || epoch != _loadEpoch) return;
      _refundKeys.remove(target.id);
      _refundAmountCtrl.clear();
      _refundReasonCtrl.clear();
      setState(() {
        _refundTarget = null;
        _message = 'Refund ${res['status']}';
        _busyId = null;
      });
      await _load();
    } catch (e) {
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _error = '$e';
        _busyId = null;
      });
    }
  }

  Future<void> _viewReceipt(PatientInvoice bill) async {
    if (_busyId != null) return;
    final epoch = _loadEpoch;
    setState(() {
      _busyId = bill.id;
      _error = null;
    });
    try {
      final receipt = await _repo.fetchReceipt(bill);
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _receipt = receipt;
        _busyId = null;
      });
    } catch (e) {
      if (!mounted || epoch != _loadEpoch) return;
      setState(() {
        _error = '$e';
        _busyId = null;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final hi = Localizations.maybeLocaleOf(context)?.languageCode == 'hi';
    if (_loading) return const Center(child: CircularProgressIndicator());
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          hi ? 'बिल, भुगतान और रिफंड (TEST ONLY)' : 'Bills, Payments & Refunds (TEST ONLY)',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 8),
        Wrap(
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(hi ? 'सिम्युलेटेड परिणाम: ' : 'Simulated outcome: '),
            DropdownButton<String>(
              value: _selectedOutcome,
              items: const [
                DropdownMenuItem(value: 'CAPTURED', child: Text('CAPTURED')),
                DropdownMenuItem(value: 'PENDING', child: Text('PENDING')),
                DropdownMenuItem(value: 'FAILED', child: Text('FAILED')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _selectedOutcome = v);
              },
            ),
          ],
        ),
        if (_error != null)
          Text(_error!, style: const TextStyle(color: Colors.red)),
        if (_error != null)
          TextButton(onPressed: _busyId == null ? _load : null,
            child: Text(hi ? 'फिर कोशिश करें' : 'Retry')),
        if (_message != null)
          Text(_message!, style: const TextStyle(color: Colors.green)),
        if (_bills.isEmpty && _error == null)
          Text(hi ? 'कोई बिल उपलब्ध नहीं है।' : 'No invoices available.'),
        for (final bill in _bills)
          Card(
            child: ListTile(
              title: Text('${bill.laboratoryName} · ${bill.orderNumber}'),
              subtitle: Text(
                hi
                    ? 'कुल ₹${bill.total} · भुगतान ₹${bill.paid} · शेष ₹${bill.due}'
                    : 'Total ₹${bill.total} · Paid ₹${bill.paid} · Due ₹${bill.due}',
              ),
              trailing: Wrap(
                spacing: 8,
                children: [
                  if (bill.dueAmount > 0 && bill.cancellationReason == null)
                    ElevatedButton(
                      onPressed: _busyId == null ? () => _pay(bill) : null,
                      child: Text(hi ? 'TEST ONLY भुगतान' : 'TEST ONLY Pay'),
                    ),
                  if (bill.paidAmount > 0)
                    OutlinedButton(
                      onPressed: _busyId == null ? () => _viewReceipt(bill) : null,
                      child: Text(hi ? 'रसीद' : 'Receipt'),
                    ),
                ],
              ),
            ),
          ),
        if (_receipt != null)
          Card(
            color: const Color(0xFFF5F9FC),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Text(
                hi
                    ? '${_receipt!.receiptRef} · ${_receipt!.status} · ${_receipt!.currency} ${_receipt!.confirmedPaid} · मूल ₹${_receipt!.total} · रिफंड ₹${_receipt!.confirmedRefunded} · शुद्ध ₹${_receipt!.netPaid}'
                    : '${_receipt!.receiptRef} · ${_receipt!.status} · ${_receipt!.currency} ${_receipt!.confirmedPaid} · Total ₹${_receipt!.total} · Refunded ₹${_receipt!.confirmedRefunded} · Net ₹${_receipt!.netPaid}',
              ),
            ),
          ),
        if (_paymentOrders.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            hi ? 'भुगतान इतिहास एवं लंबित पुनर्प्राप्ति' : 'Payment History & Pending Recovery',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          for (final po in _paymentOrders)
            Card(
              child: ListTile(
                title: Text('${po.orderNumber} · ₹${po.amount} · ${po.status}'),
                subtitle: Text('${po.laboratoryName} · ${po.providerOrderRef}'),
                trailing: Wrap(
                  spacing: 6,
                  children: [
                    if (po.isPending)
                      ElevatedButton(
                        onPressed: _busyId == null ? () => _recoverOrder(po, 'CAPTURED') : null,
                        child: Text(hi ? 'भुगतान पुष्टि' : 'Confirm'),
                      ),
                    if (po.isRefundable)
                      OutlinedButton(
                        onPressed: _busyId == null
                            ? () {
                                _refundAmountCtrl.text = po.amount;
                                setState(() => _refundTarget = po);
                              }
                            : null,
                        child: Text(hi ? 'रिफंड अनुरोध' : 'Request Refund'),
                      ),
                  ],
                ),
              ),
            ),
        ],
        if (_refundTarget != null)
          Card(
            color: const Color(0xFFFFFBF2),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    hi
                        ? 'रिफंड अनुरोध (${_refundTarget!.orderNumber})'
                        : 'Request Refund (${_refundTarget!.orderNumber})',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  TextField(
                    controller: _refundAmountCtrl,
                    decoration: InputDecoration(
                      labelText: hi ? 'राशि (INR)' : 'Amount (INR)',
                    ),
                  ),
                  TextField(
                    controller: _refundReasonCtrl,
                    decoration: InputDecoration(
                      labelText: hi ? 'कारण' : 'Reason',
                    ),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    children: [
                      ElevatedButton(
                        onPressed: _busyId == null ? _submitRefund : null,
                        child: Text(hi ? 'रिफंड भेजें' : 'Submit Refund'),
                      ),
                      const SizedBox(width: 8),
                      TextButton(
                        onPressed: _busyId == null ? () => setState(() => _refundTarget = null) : null,
                        child: Text(hi ? 'रद्द करें' : 'Cancel'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        if (_refunds.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            hi ? 'रिफंड इतिहास' : 'Refund History',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          for (final rf in _refunds)
            Card(
              child: ListTile(
                title: Text('${rf.orderNumber} · ₹${rf.amount} · ${rf.status}'),
                subtitle: Text(
                  rf.decisionNote != null ? '${rf.reason} · ${rf.decisionNote}' : rf.reason,
                ),
              ),
            ),
        ],
      ],
    );
  }
}