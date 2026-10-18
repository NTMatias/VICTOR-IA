import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: root
    focus: true
    required property QtObject home
    required property QtObject ai
    property var c: home.state.colors
    property var s: ai.state
    readonly property bool keyMasked: keyEntry.echoMode===TextInput.Password
    function glyph(name,tone) { return "image://victorHome/icon/"+name+"/"+(tone || "accent")+"/"+home.state.themeVersion }
    function brand(provider) { return "image://victorHome/brand/"+provider.toLowerCase()+"/text/"+home.state.themeVersion }
    color: c.background
    ScrollView {
        id: scroll;objectName: "quickAiScroll";anchors.fill: parent;anchors.margins: 26;clip: true;contentWidth: availableWidth
        ColumnLayout {
            width: scroll.availableWidth;spacing: 18
            GridLayout {
                columns: root.width<720 ? 1 : 2
                Layout.fillWidth: true
                ColumnLayout { Layout.fillWidth: true;spacing: 7
                    Text { text: "Modelos e inteligencia artificial";font.pixelSize: root.width>1000 ? 32 : 26;font.weight: Font.DemiBold;color: root.c.text;wrapMode: Text.Wrap;Layout.fillWidth: true }
                    Text { text: "Administra los modelos, parámetros y mecanismos de respaldo.";font.pixelSize: 15;color: root.c.muted;wrapMode: Text.Wrap;Layout.fillWidth: true }
                }
                ActionButton { colors: root.c;text: "Guardar cambios";iconSource: root.glyph("check","on_brand");primary: true;onClicked: ai.save() }
            }
            GridLayout {
                columns: root.width<600 ? 1 : 3
                Layout.fillWidth: true
                ActionButton { colors: root.c;text: "Proveedores";iconSource: root.glyph("memory");onClicked: {} }
                Item { visible: root.width>=600;Layout.fillWidth: true }
                PremiumCombo { colors: root.c; model: ["Inteligencia artificial","Voz","Generales","Personalidad","Ollama","Visión"];onActivated: index => { if(index>0)home.navigate(["ia","voice_settings","general","personality","ollama","vision_settings"][index]); } }
            }
            GridLayout {
                Layout.fillWidth: true;columns: root.width>=980 ? 2 : 1;columnSpacing: 18;rowSpacing: 18
                ColumnLayout {
                    Layout.fillWidth: true;Layout.alignment: Qt.AlignTop;Layout.preferredWidth: (scroll.availableWidth-18)/2;spacing: 16
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 18
                        RowLayout {
                            Image { source: root.brand("OpenAI");Layout.preferredWidth: 34;Layout.preferredHeight: 34 }
                            ColumnLayout { Layout.fillWidth: true;Text { text: "Proveedor principal";font.pixelSize: 18;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Selecciona el proveedor que quieres usar como principal.";font.pixelSize: 12;color: root.c.muted;Layout.fillWidth: true;wrapMode: Text.Wrap } }
                        }
                        GridLayout {
                            Layout.fillWidth: true;columns: parent.width<420 ? 2 : 4;columnSpacing: 10;rowSpacing: 10
                            Repeater {
                                model: ["OpenAI","Anthropic","Gemini","Ollama"]
                                delegate: Button {
                                    id: provider;required property string modelData;objectName: "quickProvider"+modelData;Layout.fillWidth: true;implicitHeight: 140;hoverEnabled: true
                                    Accessible.name: modelData;checkable: true;checked: root.s.provider===modelData
                                    onClicked: ai.selectProvider(modelData)
                                    background: Rectangle { radius: 13;color: provider.checked ? root.c.selected : provider.hovered ? root.c.hover : root.c.inset;border.width: provider.checked || provider.activeFocus ? 2 : 1;border.color: provider.activeFocus ? root.c.focus : provider.checked ? root.c.brand : root.c.border }
                                    contentItem: ColumnLayout {
                                        spacing: 10
                                        Rectangle { Layout.alignment: Qt.AlignRight;Layout.preferredWidth: 13;Layout.preferredHeight: 13;radius: 7;color: provider.checked ? root.c.accent : "transparent";border.color: root.c.muted }
                                        Image { source: root.brand(provider.modelData);Layout.preferredWidth: 38;Layout.preferredHeight: 38;Layout.alignment: Qt.AlignHCenter }
                                        Text { text: provider.modelData+(provider.modelData==="Ollama" ? " Local":" API");font.pixelSize: 13;font.weight: Font.Medium;color: root.c.text;Layout.fillWidth: true;horizontalAlignment: Text.AlignHCenter;elide: Text.ElideRight }
                                        Text { text: provider.modelData==="Ollama" ? "En tu equipo" : "De "+(provider.modelData==="Gemini" ? "Google":provider.modelData);font.pixelSize: 11;color: root.c.muted;Layout.fillWidth: true;horizontalAlignment: Text.AlignHCenter;elide: Text.ElideRight }
                                    }
                                }
                            }
                        }
                    }
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 18
                        RowLayout {
                            Image { source: root.glyph("grid");Layout.preferredWidth: 34;Layout.preferredHeight: 34 }
                            ColumnLayout { Layout.fillWidth: true;Text { text: "Modelo activo";font.pixelSize: 18;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Modelo que se utilizará para las conversaciones.";font.pixelSize: 12;color: root.c.muted;Layout.fillWidth: true;wrapMode: Text.Wrap } }
                            ActionButton { colors: root.c;text: "Cambiar modelo";onClicked: { if(root.s.account)ai.advanced();else modelEditor.visible=!modelEditor.visible; } }
                        }
                        Rectangle {
                            Layout.fillWidth: true;implicitHeight: 78;radius: 12;color: root.c.inset;border.color: root.c.border
                            RowLayout {
                                anchors.fill: parent;anchors.margins: 14;spacing: 14
                                Image { source: root.brand(root.s.provider);Layout.preferredWidth: 38;Layout.preferredHeight: 38 }
                                ColumnLayout { Layout.fillWidth: true;Text { text: root.s.model;color: root.c.text;font.pixelSize: 18;font.weight: Font.DemiBold;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText } Text { text: root.s.connection;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;elide: Text.ElideRight;textFormat: Text.PlainText } }
                            }
                        }
                        TextField { id: modelEditor;visible: false;Layout.fillWidth: true;text: root.s.account ? "" : root.s.model;placeholderText: "Identificador del modelo";onEditingFinished: ai.setModel(text);Accessible.name: "Modelo del proveedor";color: root.c.text;background: Rectangle { radius: 9;color: root.c.inset;border.color: modelEditor.activeFocus ? root.c.focus : root.c.border } }
                    }
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 18
                        RowLayout { Image { source: root.glyph("refresh");Layout.preferredWidth: 34;Layout.preferredHeight: 34 } ColumnLayout { Layout.fillWidth: true;Text { text: "Orden de respaldo";font.pixelSize: 18;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Si el proveedor principal no está disponible, se usará el siguiente.";font.pixelSize: 12;color: root.c.muted;wrapMode: Text.Wrap;Layout.fillWidth: true } } }
                        Flow {
                            Layout.fillWidth: true;spacing: 8
                            Repeater { model: root.s.fallback
                                delegate: ActionButton {
                                    required property string modelData;required property int index;colors: root.c;text: (index+1)+"  "+modelData
                                    onClicked: orderMenu.open()
                                    Menu { id: orderMenu;MenuItem { text: "Subir";onTriggered: ai.fallbackAction(modelData,-1) } MenuItem { text: "Bajar";onTriggered: ai.fallbackAction(modelData,1) } MenuItem { text: "Quitar";onTriggered: ai.fallbackAction(modelData,2) } }
                                }
                            }
                        }
                        Text { visible: root.s.fallback.length===0;text: "Sin respaldo configurado";color: root.c.muted;font.pixelSize: 12 }
                        RowLayout { PremiumCombo { colors: root.c; id: fallbackProvider;model: ["OpenAI","Anthropic","Gemini","Ollama"];Layout.fillWidth: true } ActionButton { colors: root.c;text: "Añadir";onClicked: ai.fallbackAction(fallbackProvider.currentText,0) } }
                    }
                    ActionButton { colors: root.c;text: "Avanzado · cuenta y conexión";iconSource: root.glyph("settings");Layout.fillWidth: true;Layout.minimumWidth: 0;onClicked: ai.advanced() }
                }
                ColumnLayout {
                    Layout.fillWidth: true;Layout.alignment: Qt.AlignTop;Layout.preferredWidth: (scroll.availableWidth-18)/2;spacing: 16
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 18
                        RowLayout { Image { source: root.glyph("settings");Layout.preferredWidth: 34;Layout.preferredHeight: 34 } ColumnLayout { Layout.fillWidth: true;Text { text: "Parámetros de generación";font.pixelSize: 18;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Ajusta el comportamiento del modelo en las respuestas.";font.pixelSize: 12;color: root.c.muted;Layout.fillWidth: true;wrapMode: Text.Wrap } } }
                        ParameterRow { colors: root.c;title: "Temperatura";minimum: 0;maximum: 2;step: 0.01;value: root.s.temperature;lower: "Más preciso";upper: "Más creativo";enabled: !root.s.account;onEdited: value => ai.parameter("temperature",value) }
                        ParameterRow { colors: root.c;title: "Límite de tokens";minimum: 128;maximum: 16384;step: 128;value: root.s.maxTokens;lower: "128";upper: "16 384";enabled: !root.s.account;onEdited: value => ai.parameter("max_tokens",value) }
                        ParameterRow { colors: root.c;title: "Contexto conversacional";minimum: 8000;maximum: 80000;step: 1000;value: root.s.contextChars;lower: "8 000";upper: "80 000";onEdited: value => ai.parameter("context_chars",value) }
                        Text { text: "Nivel de razonamiento";color: root.c.text;font.pixelSize: 14 }
                        RowLayout {
                            Layout.fillWidth: true;spacing: 0
                            Repeater { model: [{label:"Bajo",value:"low"},{label:"Medio",value:"medium"},{label:"Alto",value:"high"}]
                                delegate: Button {
                                    id: effort;required property var modelData;objectName: "quickReasoning"+modelData.value;Layout.fillWidth: true;implicitHeight: 42;text: modelData.label;checkable: true;checked: root.s.reasoning===modelData.value;onClicked: ai.reasoning(modelData.value)
                                    background: Rectangle { color: effort.checked ? root.c.selected : root.c.inset;radius: 9;border.width: effort.checked || effort.activeFocus ? 2 : 1;border.color: effort.activeFocus ? root.c.focus : effort.checked ? root.c.brand : root.c.border }
                                    contentItem: Text { text: effort.text;color: root.c.text;font.pixelSize: 14;horizontalAlignment: Text.AlignHCenter;verticalAlignment: Text.AlignVCenter }
                                }
                            }
                        }
                        Text { text: "Controla el esfuerzo de razonamiento del modelo.";color: root.c.muted;font.pixelSize: 11 }
                    }
                    GlassCard {
                        colors: root.c;Layout.fillWidth: true;padding: 18
                        RowLayout {
                            Image { source: root.glyph("lock");Layout.preferredWidth: 34;Layout.preferredHeight: 34 }
                            ColumnLayout { Layout.fillWidth: true;Text { text: "Claves API personales";font.pixelSize: 18;font.weight: Font.DemiBold;color: root.c.text;Layout.fillWidth: true;wrapMode: Text.Wrap } Text { text: "Se almacenan cifradas en tu equipo.";font.pixelSize: 12;color: root.c.muted } }
                            PremiumCombo { colors: root.c; model: ["OpenAI","Anthropic","Gemini"];currentIndex: model.indexOf(root.s.keyProvider);onActivated: index => { keyEntry.echoMode=TextInput.Password;ai.keyProvider(currentText); } }
                        }
                        TextField {
                            id: keyEntry;objectName: "quickApiKey";Layout.fillWidth: true;implicitHeight: 48;maximumLength: 4096;text: ai.keyDraft;echoMode: TextInput.Password;placeholderText: "Pega una clave nueva para guardar o reemplazar…"
                            color: root.c.text;placeholderTextColor: root.c.muted;font.pixelSize: 13;selectByMouse: true
                            background: Rectangle { radius: 10;color: root.c.inset;border.color: keyEntry.activeFocus ? root.c.focus : root.c.border }
                            onTextEdited: ai.setKey(text);Accessible.name: "Nueva clave API de "+root.s.keyProvider
                        }
                        Text { text: root.s.keyStatus;color: root.c.muted;font.pixelSize: 12;Layout.fillWidth: true;wrapMode: Text.Wrap;textFormat: Text.PlainText }
                        Flow {
                            Layout.fillWidth: true;spacing: 8
                            ActionButton { colors: root.c;text: "Mostrar";onClicked: keyEntry.echoMode=keyEntry.echoMode===TextInput.Password ? TextInput.Normal : TextInput.Password }
                            ActionButton { colors: root.c;text: "Guardar clave";primary: true;onClicked: ai.keyAction("save") }
                            ActionButton { colors: root.c;text: "Probar conexión";onClicked: ai.keyAction("test") }
                            ActionButton { colors: root.c;text: "Quitar clave";danger: true;onClicked: ai.keyAction("remove") }
                        }
                        ActionButton { colors: root.c;text: "Obtener clave oficial ↗";onClicked: ai.keyAction("official") }
                    }
                }
            }
            Text { text: root.s.message;color: root.c.accent;wrapMode: Text.Wrap;Layout.fillWidth: true;font.pixelSize: 13;textFormat: Text.PlainText }
        }
    }
    Connections { target: ai;function onKeyDraftChanged() { if(keyEntry.text!==ai.keyDraft)keyEntry.text=ai.keyDraft } }
}
