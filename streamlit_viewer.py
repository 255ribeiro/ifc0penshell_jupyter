"""
IFC Model Viewer with Streamlit and web-ifc-viewer
===================================================

Installation:
pip install streamlit ifcopenshell

Usage:
streamlit run ifc_viewer.py

Then upload an IFC file to visualize it in 3D and explore its properties.
"""

import warnings
warnings.filterwarnings('ignore')

import streamlit as st
import streamlit.components.v1 as components
import ifcopenshell
import ifcopenshell.util.element as Element
import base64
import os
import tempfile
import logging

# Suppress unnecessary warnings
logging.getLogger('streamlit').setLevel(logging.ERROR)

# Page configuration
st.set_page_config(
    page_title="IFC Model Viewer",
    page_icon="🏗️",
    layout="wide"
)

def create_ifc_viewer_html(ifc_file_path):
    """Creates HTML with web-ifc-viewer"""
    
    # Read IFC file and convert to base64
    with open(ifc_file_path, 'rb') as f:
        ifc_data = f.read()
    ifc_base64 = base64.b64encode(ifc_data).decode()
    
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                width: 100%;
                height: 100vh;
                overflow: hidden;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }}
            #viewer-container {{
                width: 100%;
                height: 600px;
                position: relative;
            }}
            #loading {{
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                text-align: center;
                z-index: 1000;
                background: rgba(255, 255, 255, 0.95);
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 4px 20px rgba(0,0,0,0.1);
            }}
            #loading h2 {{
                font-size: 20px;
                margin-bottom: 15px;
                color: #333;
            }}
            .spinner {{
                border: 3px solid #f3f3f3;
                border-top: 3px solid #3498db;
                border-radius: 50%;
                width: 40px;
                height: 40px;
                animation: spin 1s linear infinite;
                margin: 20px auto;
            }}
            @keyframes spin {{
                0% {{ transform: rotate(0deg); }}
                100% {{ transform: rotate(360deg); }}
            }}
        </style>
        <link rel="stylesheet" href="https://unpkg.com/web-ifc-viewer@1.0.196/dist/viewer.css">
    </head>
    <body>
        <div id="viewer-container">
            <div id="loading">
                <h2>🏗️ Loading IFC Model</h2>
                <div class="spinner"></div>
                <p>Please wait...</p>
            </div>
        </div>

        <script src="https://unpkg.com/web-ifc-viewer@1.0.196/dist/viewer.js"></script>

        <script>
            const container = document.getElementById('viewer-container');
            const loadingDiv = document.getElementById('loading');

            async function loadModel() {{
                try {{
                    // Create viewer
                    const viewer = new IfcViewerAPI({{ 
                        container,
                        backgroundColor: new THREE.Color(0xf0f0f0)
                    }});

                    // Setup WASM path
                    await viewer.IFC.setWasmPath('https://unpkg.com/web-ifc@0.0.44/');

                    // Initialize viewer
                    await viewer.axes.setAxes();
                    await viewer.grid.setGrid();

                    // Decode base64 IFC data
                    const binaryString = atob('{ifc_base64}');
                    const bytes = new Uint8Array(binaryString.length);
                    for (let i = 0; i < binaryString.length; i++) {{
                        bytes[i] = binaryString.charCodeAt(i);
                    }}

                    // Create blob and load
                    const blob = new Blob([bytes], {{ type: 'application/x-step' }});
                    const url = URL.createObjectURL(blob);

                    // Load model
                    const model = await viewer.IFC.loadIfcUrl(url);
                    
                    // Fit to frame
                    await viewer.context.fitToFrame();

                    // Clean up
                    URL.revokeObjectURL(url);

                    // Hide loading
                    loadingDiv.style.display = 'none';

                    console.log('IFC model loaded successfully');

                }} catch (error) {{
                    console.error('Error loading IFC:', error);
                    loadingDiv.innerHTML = `
                        <h2 style="color: #e74c3c;">❌ Error Loading Model</h2>
                        <p style="margin-top: 10px; color: #666;">${{error.message}}</p>
                        <p style="margin-top: 10px; font-size: 12px; color: #999;">
                            Make sure you uploaded a valid IFC file.
                        </p>
                    `;
                }}
            }}

            // Load when ready
            loadModel();
        </script>
    </body>
    </html>
    """
    
    return html_code

def get_ifc_properties(ifc_model, element):
    """Extract properties from an IFC element"""
    properties = {}
    
    properties['GlobalId'] = element.GlobalId if hasattr(element, 'GlobalId') else 'N/A'
    properties['Type'] = element.is_a()
    properties['Name'] = element.Name if hasattr(element, 'Name') else 'N/A'
    properties['Description'] = element.Description if hasattr(element, 'Description') else 'N/A'
    
    try:
        psets = Element.get_psets(element)
        if psets:
            properties['Property Sets'] = psets
    except:
        pass
    
    return properties

def analyze_ifc_model(ifc_file_path):
    """Analyze IFC model and return statistics"""
    model = ifcopenshell.open(ifc_file_path)
    
    stats = {
        'schema': model.schema,
        'element_count': len(list(model.by_type('IfcElement'))),
        'element_types': {}
    }
    
    for element_type in ['IfcWall', 'IfcSlab', 'IfcColumn', 'IfcBeam', 'IfcDoor', 
                         'IfcWindow', 'IfcStair', 'IfcRoof', 'IfcSpace', 'IfcFurnishingElement']:
        elements = model.by_type(element_type)
        if elements:
            stats['element_types'][element_type] = len(elements)
    
    return model, stats

# Main UI
st.title("🏗️ IFC Model Viewer & Explorer")
st.markdown("Upload an IFC file to visualize it in 3D using **web-ifc-viewer** and explore properties with **IfcOpenShell**")

# Sidebar
with st.sidebar:
    st.header("📁 Upload IFC File")
    uploaded_file = st.file_uploader("Choose an IFC file", type=['ifc'])
    
    st.markdown("---")
    st.markdown("""
    ### 🖱️ Viewer Controls
    - **Left Click + Drag**: Rotate view
    - **Right Click + Drag**: Pan view  
    - **Scroll Wheel**: Zoom in/out
    
    ### 🚀 Technology Stack
    - **web-ifc-viewer** - Professional IFC viewer
    - **IfcOpenShell** - IFC data processing
    - **Streamlit** - Web interface
    
    ### 💡 Tips
    - Upload files under 50MB for best performance
    - Complex models may take 10-30 seconds to load
    - Check browser console if issues occur
    """)

# Main content
if uploaded_file is not None:
    with tempfile.NamedTemporaryFile(delete=False, suffix='.ifc') as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_file_path = tmp_file.name
    
    try:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("3D Viewer")
            st.info("⏳ Loading 3D model... This may take a moment for large files.")
            viewer_html = create_ifc_viewer_html(tmp_file_path)
            components.html(viewer_html, height=650, scrolling=False)
        
        with col2:
            st.subheader("Model Information")
            
            with st.spinner("Analyzing IFC model..."):
                model, stats = analyze_ifc_model(tmp_file_path)
            
            st.metric("IFC Schema", stats['schema'])
            st.metric("Total Elements", stats['element_count'])
            
            if stats['element_types']:
                st.markdown("#### Element Types")
                for element_type, count in sorted(stats['element_types'].items(), key=lambda x: x[1], reverse=True):
                    st.write(f"**{element_type.replace('Ifc', '')}**: {count}")
            else:
                st.warning("No standard BIM elements found")
        
        st.markdown("---")
        st.subheader("🔍 Element Explorer")
        
        element_type = st.selectbox(
            "Select element type to explore",
            ['IfcWall', 'IfcSlab', 'IfcColumn', 'IfcBeam', 'IfcDoor', 
             'IfcWindow', 'IfcStair', 'IfcRoof', 'IfcSpace', 'IfcFurnishingElement']
        )
        
        elements = model.by_type(element_type)
        
        if elements:
            st.write(f"Found **{len(elements)}** {element_type} elements")
            
            element_names = [f"{elem.GlobalId[:8]}... - {elem.Name if hasattr(elem, 'Name') and elem.Name else 'Unnamed'}" 
                           for elem in elements[:100]]
            
            if element_names:
                selected_element_idx = st.selectbox(
                    f"Select {element_type} to view properties (showing first 100)",
                    range(min(len(elements), 100)),
                    format_func=lambda i: element_names[i]
                )
                
                if selected_element_idx is not None:
                    element = elements[selected_element_idx]
                    properties = get_ifc_properties(model, element)
                    
                    col_a, col_b = st.columns(2)
                    
                    with col_a:
                        st.markdown("#### Basic Properties")
                        for key, value in properties.items():
                            if key != 'Property Sets':
                                st.write(f"**{key}**: {value}")
                    
                    with col_b:
                        if 'Property Sets' in properties and properties['Property Sets']:
                            st.markdown("#### Property Sets")
                            st.json(properties['Property Sets'])
        else:
            st.info(f"No {element_type} elements found in this model")
        
    except Exception as e:
        st.error(f"Error processing IFC file: {str(e)}")
        with st.expander("Show error details"):
            st.exception(e)
    
    finally:
        try:
            os.unlink(tmp_file_path)
        except:
            pass

else:
    st.info("👆 Upload an IFC file from the sidebar to get started")
    
    col_a, col_b, col_c = st.columns(3)
    
    with col_a:
        st.markdown("""
        ### ✨ Features
        - 🎨 3D Visualization
        - 📊 Model Statistics
        - 🔍 Property Explorer
        - 🏗️ BIM Data Access
        """)
    
    with col_b:
        st.markdown("""
        ### 📋 Supported
        - IFC2x3
        - IFC4
        - IFC4x1
        - IFC4x3
        """)
    
    with col_c:
        st.markdown("""
        ### 🎯 Best For
        - Architecture
        - Structural
        - MEP Models
        - Coordination
        """)
    
    st.markdown("---")
    st.markdown("""
    ### 🔧 Quick Start Guide
    
    1. **Click "Browse files"** in the sidebar
    2. **Select your IFC file** (supports .ifc files)
    3. **Wait for loading** - Progress shown in viewer
    4. **Explore your model** - Rotate, pan, zoom
    5. **View properties** - Select elements below
    
    Need help? Check the browser console (F12) for detailed error messages.
    """)

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; font-size: 12px;'>
    Built with ❤️ using Streamlit • IfcOpenShell • web-ifc-viewer
</div>
""", unsafe_allow_html=True)