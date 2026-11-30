import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons

// One glyph per color role. Theme Matrix screenshots it under every theme;
// `theme-matrix lint` checks the same roles against each palette.
Item {
  id: root
  property string moduleName: ""
  property var settings: ({})
  property var bar: null
  readonly property bool vertical: bar ? !!bar.vertical : false

  readonly property int barSize: bar && bar.barSize > 0 ? bar.barSize : 26
  implicitWidth: vertical ? barSize : row.implicitWidth + 12
  implicitHeight: vertical ? col.implicitHeight + 12 : barSize

  readonly property var swatches: [
    { t: "Txt", c: Commons.Color.bar.text },
    { t: "Acc", c: Commons.Color.accent },
    { t: "Mut", c: Commons.Color.muted },
    { t: "Urg", c: Commons.Color.urgent }
  ]

  Row {
    id: row
    visible: !root.vertical
    anchors.centerIn: parent
    spacing: 8
    Repeater {
      model: root.swatches
      Text { text: modelData.t; color: modelData.c; font.family: root.bar && root.bar.fontFamily ? root.bar.fontFamily : "JetBrainsMono Nerd Font"; font.pixelSize: 12; font.bold: true }
    }
  }
  Column {
    id: col
    visible: root.vertical
    anchors.centerIn: parent
    spacing: 4
    Repeater {
      model: root.swatches
      Text { text: modelData.t.charAt(0); color: modelData.c; font.family: root.bar && root.bar.fontFamily ? root.bar.fontFamily : "JetBrainsMono Nerd Font"; font.pixelSize: 12; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
    }
  }
}
