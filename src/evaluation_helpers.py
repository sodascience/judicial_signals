from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

LINE_WIDTH = 50

def binary_classification_metrics(y_true, y_pred):
    """Return confusion-matrix counts and common binary metrics."""
    matrix = confusion_matrix(y_true, y_pred)
    tn = int(matrix[0, 0])
    fp = int(matrix[0, 1])
    fn = int(matrix[1, 0])
    tp = int(matrix[1, 1])

    accuracy = float(accuracy_score(y_true, y_pred))
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    return {
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def print_confusion_and_metrics(metrics, title=None):
    """Print confusion matrix and summary metrics in a readable table."""
    if title:
        print(title)
        print("-" * LINE_WIDTH)

    print(f"{'':20} {'Predicted Neg':>15} {'Predicted Pos':>15}")
    print(f"{'Actual Neg':20} {metrics['tn']:>15} {metrics['fp']:>15}")
    print(f"{'Actual Pos':20} {metrics['fn']:>15} {metrics['tp']:>15}")
    print("-" * LINE_WIDTH)

    print(f"  Accuracy:  {metrics['accuracy']:.4f}")
    print(f"  Precision: {metrics['precision']:.4f}")
    print(f"  Recall:    {metrics['recall']:.4f}")
    print(f"  F1-Score:  {metrics['f1']:.4f}")
    print("-" * LINE_WIDTH)