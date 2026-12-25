import QtQuick 2.15
import org.kde.kirigami as Kirigami

Item {
    id: compactRoot

    property var steamData: null
    signal expandRequested()

    Kirigami.Icon {
        anchors.centerIn: parent
        width: parent.height
        height: parent.height
        source: "steam"
        active: mouseArea.containsMouse

        MouseArea {
            id: mouseArea
            anchors.fill: parent
            hoverEnabled: true
            onClicked: compactRoot.expandRequested()
        }
    }

    // Badge with the number of recently played games
    Rectangle {
        visible: compactRoot.steamData && compactRoot.steamData.recent_games && compactRoot.steamData.recent_games.length > 0
        anchors.right: parent.right
        anchors.top: parent.top
        width: 16
        height: 16
        radius: 8
        color: Kirigami.Theme.highlightColor

        Text {
            anchors.centerIn: parent
            text: compactRoot.steamData && compactRoot.steamData.recent_games ? compactRoot.steamData.recent_games.length : ""
            color: Kirigami.Theme.highlightedTextColor
            font.pointSize: 8
            font.bold: true
        }
    }
}
