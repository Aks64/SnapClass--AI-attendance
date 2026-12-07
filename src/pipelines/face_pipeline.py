
import dlib
import numpy as np
import face_recognition_models
import streamlit as st

from src.database.db import get_all_students

# Starting value. Tune it using genuine and unknown face tests.
FACE_THRESHOLD = 0.45


@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector()

    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec


def get_face_embeddings(image_np):
    detector, sp, facerec = load_dlib_models()

    image_np = np.ascontiguousarray(
        np.asarray(image_np, dtype=np.uint8)
    )

    if image_np.ndim != 3 or image_np.shape[2] != 3:
        return []

    faces = detector(image_np, 1)
    encodings = []

    for face in faces:
        shape = sp(image_np, face)

        descriptor = facerec.compute_face_descriptor(
            image_np, shape, 1
        )

        encodings.append(
            np.asarray(descriptor, dtype=np.float64)
        )

    return encodings


def get_trained_model():
    # Read the latest database entries each time.
    students = get_all_students() or []

    X = []
    y = []

    for student in students:
        embedding = student.get("face_embedding")
        student_id = student.get("student_id")

        if embedding is None or student_id is None:
            continue

        try:
            embedding = np.asarray(embedding, dtype=np.float64)

            if embedding.shape != (128,):
                continue

            if not np.all(np.isfinite(embedding)):
                continue

            X.append(embedding)
            y.append(str(student_id))

        except (TypeError, ValueError):
            continue

    if not X:
        return None

    return {
        "X": np.vstack(X),
        "y": y
    }


def train_classifier():
    # Retained so your existing registration code still works.
    return get_trained_model() is not None


def predict_attendance(class_image_np):
    encodings = get_face_embeddings(class_image_np)

    detected_student = {}

    if not encodings:
        return detected_student, [], 0

    model_data = get_trained_model()

    if model_data is None:
        return detected_student, [], len(encodings)

    X_train = model_data["X"]
    y_train = model_data["y"]

    all_students = sorted(set(y_train))

    for encoding in encodings:
        # Distance from this face to every registered embedding.
        distances = np.linalg.norm(
            X_train - encoding, axis=1
        )

        # Keep the minimum distance for each student.
        student_distances = {}

        for index, student_id in enumerate(y_train):
            distance = float(distances[index])

            if (
                student_id not in student_distances
                or distance < student_distances[student_id]
            ):
                student_distances[student_id] = distance

        best_id, best_distance = min(
            student_distances.items(),
            key=lambda item: item[1]
        )

        # Debug information: use this while testing.
        st.write(
            "Best face distance:",
            round(best_distance, 4)
        )

        # Accept only if the closest stored embedding passes.
        if best_distance <= FACE_THRESHOLD:
            detected_student[best_id] = True
        else:
            st.warning(
                "Face not recognized. You might be a new student."
            )

    return detected_student, all_students, len(encodings)
