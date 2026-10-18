import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: row
    required property var colors
    required property string title
    property real value: 0
    property real minimum: 0
    property real maximum: 100
    property real step: 1
    property string lower: ""
    property string upper: ""
    signal edited(real value)
    Layout.fillWidth: true;spacing: 4
    GridLayout {
        columns: row.width<420 ? 2 : 3
        Layout.fillWidth: true;columnSpacing: 16;rowSpacing: 4
        Text { text: row.title;color: row.colors.text;font.pixelSize: 14;Layout.columnSpan: row.width<420 ? 2 : 1;Layout.preferredWidth: 160;Layout.maximumWidth: row.width<420 ? parent.width : parent.width*0.38;wrapMode: Text.Wrap }
        PremiumSlider { colors: row.colors;Layout.fillWidth: true;from: row.minimum;to: row.maximum;stepSize: row.step;value: row.value;onMoved: row.edited(value);Accessible.name: row.title }
        TextField {
            objectName: "quickParameterValue";Layout.preferredWidth: 76;text: String(row.value);color: row.colors.text;font.pixelSize: 14;horizontalAlignment: TextInput.AlignHCenter
            validator: DoubleValidator { bottom: row.minimum;top: row.maximum;decimals: 2;notation: DoubleValidator.StandardNotation;locale: "en_US" }
            background: Rectangle { radius: 9;color: row.colors.inset;border.color: parent.activeFocus ? row.colors.focus : row.colors.border }
            onEditingFinished: {const number=Number(text);if (isFinite(number)) row.edited(number);}
            Accessible.name: row.title+" · valor"
        }
    }
    RowLayout { Layout.fillWidth: true;Layout.leftMargin: row.width<420 ? 0 : 176;Layout.rightMargin: 90;Text { text: row.lower;color: row.colors.muted;font.pixelSize: 11;Layout.fillWidth: true } Text { text: row.upper;color: row.colors.muted;font.pixelSize: 11 } }
}
