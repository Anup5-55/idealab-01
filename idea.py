import streamlit as st
from gradio_client import Client, handle_file
from PIL import Image
import tempfile
import os

st.set_page_config(page_title="Virtual Try-On & Fit Advisor", layout="wide")
st.title("Virtual Try-On & Smart Fit Advisor")

# Standard size chart in cm (Garment measurements)
SIZE_CHART = {
    "S":  {"chest": 92,  "waist": 76},
    "M":  {"chest": 98,  "waist": 82},
    "L":  {"chest": 104, "waist": 88},
    "XL": {"chest": 110, "waist": 94},
}

def check_fit(user_chest, user_waist, selected_size):
    garment = SIZE_CHART[selected_size]
    chest_ease = garment["chest"] - user_chest
    waist_ease = garment["waist"] - user_waist

    def tag(ease):
        if ease < 2:
            return "Tight"
        elif ease <= 6:
            return "Good Fit"
        return "Loose"

    # Recommend closest size with 2-6 cm ease on chest
    recommended = "XL"
    for size, dims in SIZE_CHART.items():
        if dims["chest"] - user_chest >= 2:
            recommended = size
            break

    return tag(chest_ease), tag(waist_ease), recommended

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload Photos & Measurements")
    person_file = st.file_uploader("Upload Full-Body Photo", type=["jpg", "jpeg", "png"])
    cloth_file = st.file_uploader("Upload Clothing Photo", type=["jpg", "jpeg", "png"])

    selected_size = st.selectbox("Select Garment Size to Try", list(SIZE_CHART.keys()), index=1)
    user_chest = st.slider("Your Chest (cm)", 75, 120, 94)
    user_waist = st.slider("Your Waist (cm)", 60, 110, 78)

    run_btn = st.button("Try On & Check Fit", type="primary")

with col2:
    st.subheader("2. Virtual Try-On & Fit Verdict")
    if run_btn:
        # Step A: Show Fit Verdict immediately
        chest_fit, waist_fit, rec_size = check_fit(user_chest, user_waist, selected_size)
        st.info(f"**Size {selected_size} Fit:** Chest is **{chest_fit}** | Waist is **{waist_fit}**")
        if rec_size != selected_size:
            st.warning(f"Recommended size for your measurements: **Size {rec_size}**")
        else:
            st.success(f"Size **{selected_size}** is the best match for your measurements.")

        # Step B: Run Virtual Try-On via Hugging Face Space
        if person_file and cloth_file:
            with st.spinner("Generating virtual try-on (takes 20–40 seconds)..."):
                try:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as p_tmp, \
                         tempfile.NamedTemporaryFile(delete=False, suffix=".png") as c_tmp:
                        p_tmp.write(person_file.read())
                        c_tmp.write(cloth_file.read())
                        p_path, c_path = p_tmp.name, c_tmp.name

                    client = Client("yisol/IDM-VTON")
                    result = client.predict(
                        dict={"background": handle_file(p_path), "layers": [], "composite": None},
                        garm_img=handle_file(c_path),
                        garment_des="casual wear",
                        is_checked=True,
                        is_checked_crop=False,
                        denoise_steps=30,
                        seed=42,
                        api_name="/tryon"
                    )
                    output_img = Image.open(result[0])
                    st.image(output_img, caption=f"Virtual Try-On (Size {selected_size})", use_container_width=True)

                    os.remove(p_path)
                    os.remove(c_path)
                except Exception as e:
                    st.error(f"Free VTON server is currently busy or rate-limited: {e}")
                    st.caption("Tip: Try again in a minute, or add a free Hugging Face token to avoid queue limits.")
        else:
            st.warning("Upload both a full-body photo and a clothing photo to see the visual try-on.")
