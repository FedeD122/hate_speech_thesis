import json
from pathlib import Path

import pandas as pd


def get_indexes_from_prediction(text, prediction):
    if prediction == 'absent':
        return -1, -1

    if prediction not in text:
        print(f'Prediction {prediction} not found in {text}')
        return -1, -1

    pos = text.index(prediction)
    return pos, pos + len(prediction)


def get_predictions_from_instance(text, text_id, predictions, models):

    prediction_info = []
    for prediction, model in zip(predictions, models):
        model_info = []
        for label_name, label_text in prediction.items():
            start, end = get_indexes_from_prediction(text, label_text)

            if start == -1 and end == -1:
                continue

            model_info.append({
                'id': f'{text_id}_{label_name}',
                'from_name': 'label',
                'to_name': 'text',
                'type': 'labels',
                'value': {
                    'start': start,
                    'end': end,
                    'score': 1.0,
                    'text': label_text,
                    'labels': [label_name]
                }
            })

        prediction_info.append({
            'model_version': model,
            'score': 1.0,
            'result': model_info
        })

    return prediction_info

if __name__ == '__main__':
    data_path = Path(__file__).parent.resolve().joinpath('data', 'LFTW')
    original_df = pd.read_csv(data_path.joinpath('original.csv'))

    models = [
        'llama',
        'mistral',
        'qwen'
    ]
    model_predictions = {}
    lenghts = []
    for model in models:
        with open(data_path.joinpath(f'{model}.json'), 'rb') as f:
            model_predictions[model] = json.load(f)
            lenghts.append(len(model_predictions[model]))

    # Check predictions and original data are aligned
    assert len(set(lenghts)) == 1, f'Predictions are of different lengths! {lenghts}'
    assert set(lenghts) == {original_df.shape[0]}, (f'Prediction length differs from original data length! '
                                                       f'{lenghts.pop()} != {original_df.shape[0]}')

    label_studio_data = []
    for row_idx, row in original_df.iterrows():
        text = row['text']

        row_prediction = get_predictions_from_instance(text=text,
                                                       text_id=row_idx,
                                                       predictions=[model_predictions[model][row_idx] for model in models],
                                                       models=models)


        label_studio_data.append({
            'data': {
                'text': text
            },
            'predictions': row_prediction
        })

    with open(data_path.joinpath(f'label-studio_predictions.json'), 'w') as f:
        json.dump(label_studio_data, f)