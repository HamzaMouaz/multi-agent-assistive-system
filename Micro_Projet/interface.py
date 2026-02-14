import streamlit as st
import cv2
import os
from pathlib import Path
from agents.detection_objet_agent import object_detection_node, cap
from agents.state import AgentState

# Configuration de la page
st.set_page_config(
    page_title="🔍 Détecteur de Produits",
    page_icon="🛍️",
    layout="wide"
)

st.title("🛍️ Détecteur de Produits en Temps Réel")
st.markdown("---")

# Colonne gauche: Formulaire
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📝 Votre Demande")
    user_input = st.text_input(
        "Quel produit cherchez-vous?",
        placeholder="Ex: Café Lavazza, Nutella, Sprite...",
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    
    if st.button("🔍 Lancer la détection", use_container_width=True, type="primary"):
        if user_input:
            st.session_state.search_started = True
            st.session_state.search_query = user_input
        else:
            st.warning("⚠️ Veuillez entrer un produit à chercher")
    
    st.markdown("---")
    st.info("💡 La détection analysera la vidéo v6.mp4 et cherchera votre produit")

# Colonne droite: Résultats
with col2:
    if hasattr(st.session_state, 'search_started') and st.session_state.search_started:
        st.subheader("⏳ Recherche en cours...")
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            # Créer l'état pour le nœud de détection
            state = {
                "user_goal": st.session_state.search_query,
                "plan": ["detect_objects"],
                "current_step": 0,
                "perception_data": {},
                "finished": False,
                "interrupt_signal": False,
                "next_agent": ""
            }
            
            # Lancer la détection
            status_text.text("🤖 Analyse en cours...")
            progress_bar.progress(50)
            
            result = object_detection_node(state)
            
            progress_bar.progress(100)
            
            # Afficher les résultats
            st.markdown("---")
            st.subheader("📊 Résultats de la Détection")
            
            if result.get("detection_success"):
                st.success(f"✅ PRODUIT TROUVÉ: {st.session_state.search_query}")
                st.markdown(f"**Temps de recherche:** {result.get('perception_data', {}).get('search_time', 0):.1f}s")
                
                # Afficher l'image du produit trouvé
                crops_dir = Path(__file__).parent / "packages_crops"
                clean_name = st.session_state.search_query.replace(" ", "_").replace("/", "_").lower()
                image_path = crops_dir / f"{clean_name}.jpg"
                
                if image_path.exists():
                    st.markdown("---")
                    st.subheader("🖼️ Image du Produit Détecté")
                    image = cv2.imread(str(image_path))
                    if image is not None:
                        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                        st.image(image_rgb, caption=f"Produit trouvé: {st.session_state.search_query}", use_column_width=True)
                    
            else:
                st.error(f"❌ PRODUIT NON TROUVÉ: {st.session_state.search_query}")
                st.markdown(f"**Temps de recherche:** {result.get('perception_data', {}).get('search_time', 0):.1f}s")
            
            # Afficher tous les packages détectés
            st.markdown("---")
            st.subheader("📦 Tous les Packages Détectés")
            
            crops_dir = Path(__file__).parent / "packages_crops"
            clean_name = st.session_state.search_query.replace(" ", "_").replace("/", "_").lower()
            target_dir = crops_dir / clean_name
            
            if target_dir.exists() and target_dir.is_dir():
                images = list(target_dir.glob("*.jpg"))
                if images:
                    cols = st.columns(3)
                    for idx, img_path in enumerate(images):
                        with cols[idx % 3]:
                            image = cv2.imread(str(img_path))
                            if image is not None:
                                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                                st.image(image_rgb, caption=f"Package {idx+1}", use_column_width=True)
                else:
                    st.info("Aucune image trouvée")
            else:
                st.info("Dossier de produit non trouvé")
            
            # Afficher le résumé
            st.markdown("---")
            st.subheader("📋 Résumé Détaillé")
            with st.expander("Voir plus de détails"):
                st.text(result.get("perception_data", {}).get("description", "Pas de description"))
            
            st.session_state.search_started = False
            
        except Exception as e:
            st.error(f"❌ Erreur lors de la détection: {str(e)}")
            progress_bar.progress(100)
            st.session_state.search_started = False
    else:
        st.markdown("""
        ### 👋 Bienvenue!
        
        1. **Entrez le produit** que vous cherchez dans le champ à gauche
        2. **Cliquez sur "Lancer la détection"**
        3. **Consultez les résultats** avec les photos du produit
        
        ---
        
        ### 📊 Fonctionnalités:
        - ✅ Détection automatique de produits
        - 📸 Affichage des images trouvées
        - ⏱️ Chronomètre de recherche
        - 📦 Visualisation de tous les packages détectés
        """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <small>🛍️ Détecteur de Produits | Powered by YOLO + Qwen Vision</small>
</div>
""", unsafe_allow_html=True)
