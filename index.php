<?php
include ('.ht_cred.php');

$sname = 'index.php';
$cssname = 'lischde.css';
$add = 'hinzu';
$mehr = 'einfuegen';
$gek = 'gekauft';
$art = 'artkl';
$amnt = 'mng';
$eb = 'ebene'; // Ebene: 1=Daheim, 2=Ferienhaus (Bitmuster in Aktiv: 1, 2 oder 3=beide)
$artikel = ''; //Init
$anztop = 15; // 15 Top-Artikel

function query($par, $partype)
{
	if ($partype == '' )
		$partype = gettype($par);
	switch ($partype)
	{
		case 'string': 
            $ret = filter_input(INPUT_GET, $par, FILTER_SANITIZE_STRING);
            break;
		case 'int':
		default:
            $ret = filter_input(INPUT_GET, $par, FILTER_SANITIZE_NUMBER_INT);
	}
	return $ret;
}

function parse($par, $partype) // funktioniert noch nicht!!!
{
	if ($partype == '' )
		$partype = gettype($par);
	switch ($partype)
	{
		case 'string': 
            $ret = filter_input_array(INPUT_POST, $par, FILTER_SANITIZE_STRING);
            break;
		case 'int':
		default:
            $ret = filter_input_array(INPUT_POST, $par, FILTER_SANITIZE_NUMBER_INT);
	}
	return $ret;
}


echo "<!DOCTYPE HTML><html lang='de'><head><meta charset='utf-8'><title>Einkaufsliste 'Nigs vergessen'</title>";
echo "<link rel='stylesheet' href='".$cssname."'></head><body>";

// Create connection
$conn = new mysqli($dbserver, $user, $pw, $database);
// Check connection
if ($conn->connect_error) 
{
  die("Connection failed: " . $conn->connect_error);
}

// Parameter auslesen
$p1 = query($add, 'int');
$p2 = query($gek, 'int');
$p3 = query($mehr, 'int');
$artikel = query($art, 'string');
$menge = query($amnt, 'int'); // wird nicht mehr benutzt
$pe = query($eb, 'int');
if ($pe != 2)
  $pe = 1; // nur Ebene 1 (Daheim) oder 2 (Ferienhaus) zulassen
$qeb = $eb . "=" . $pe; // Ebene an Links anhängen, damit sie erhalten bleibt
$today = date('Y.m.d');

// Neue Einträge hinzufügen (POST-Methode)
if ($p3 == -1 ) 
{
  $artikel = filter_var($_POST[$art], FILTER_SANITIZE_STRING);
  $menge = 1; // Menge deaktiviert, immer 1

  if ($artikel != "")
  {
    $today = date('Y.m.d');
    $sql = "INSERT INTO $table (Titel, Menge, Aktiv, LastUsed, Wieoft) VALUES ('$artikel', $menge, $pe, '$today', 1)";
    if ($conn->query($sql) === FALSE) 
    {
      echo "Error: " . $sql . "<br>" . $conn->error;
    }
  }
}

if ($p3 > 0) // vorhandener Eintrag hinzugefügt
{
	$sql = "UPDATE $table SET Aktiv=(Aktiv | $pe) WHERE id=$p3";
	if ($conn->query($sql) === FALSE) 
	{
	  echo "Error activating record: " . $conn->error;
	}

  // Zähler hochsetzen
  $sql = "SELECT id, WieOft FROM $table WHERE id=$p3";
  $result = $conn->query($sql);
  if ($result === FALSE) 
	{
	  echo "Error getting usage: " . $conn->error;
	}
	$row = $result->fetch_assoc();
  $neu = $row["WieOft"] + 1;

	$sql = "UPDATE $table SET WieOft=$neu WHERE id=$p3";
  if ($conn->query($sql) === FALSE) 
	{
	  echo "Error increasing usage: " . $conn->error;
	}
}	

if ($p2 > 0) // Eintrag als gekauft markieren
{ 
	$sql = "UPDATE $table SET Aktiv=(Aktiv & ~$pe) WHERE id=$p2";
	if ($conn->query($sql) === FALSE) 
	{
	  echo "Error deactivating record: " . $conn->error;
	}
	$sql = "UPDATE $table SET LastUsed='$today' WHERE id=$p2";
  if ($conn->query($sql) === FALSE) 
	{
	  echo "Error updating LastUsage: " . $conn->error;
	}
}

// Maximalwert für Fontgröße ermitteln (auf aktuelle Ebene und Ansicht bezogen)
if ($p1 == 0)
  $maxwhere = "WHERE (Aktiv & $pe) != 0";
else if ($p1 == 1)
  $maxwhere = "WHERE (Aktiv & $pe) = 0";
else
  $maxwhere = "";
$maxSQL = "SELECT MAX(Wieoft) AS max FROM $table $maxwhere;";
$result = $conn->query($maxSQL);
if ($result === FALSE)
	  echo "Error calculating highest buy: " . $conn->error;
$row = $result->fetch_assoc();
$highest = $row['max'];

// Aktuelle Liste ausgeben
if ($p1 == 1) // Add-Modus
{
	$top_sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table WHERE (Aktiv & $pe) = 0 ORDER BY Wieoft DESC, Titel ASC";
 	$sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table WHERE (Aktiv & $pe) = 0 ORDER BY Titel ASC";
	$top_result = $conn->query($top_sql);
}
else if ($p1 == 2) // Statistik nach Datum
{
 	$sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table ORDER BY LastUsed DESC, Titel ASC";
}
else if ($p1 == 4) // Statistik nach Anzahl
{
 	$sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table ORDER BY Wieoft DESC, Titel ASC";
}
else // Show
{
 	//$sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table WHERE Aktiv=1 ORDER BY Wieoft DESC, Titel ASC";
 	$sql = "SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft FROM $table WHERE (Aktiv & $pe) != 0 ORDER BY Woimladen ASC, Titel ASC";
}

$result = $conn->query($sql);

// Link zur jeweils anderen Ebene (oben rechts in der Ecke)
$other = ($pe == 2) ? 1 : 2;
$elink = $sname . "?" . $eb . "=" . $other;
if ($p1 != 0)
  $elink = $elink . "&" . $add . "=" . $p1;
$ebname = ($pe == 2) ? "Ferienhaus" : "Daheim";
$othername = ($pe == 2) ? "Daheim" : "Ferienhaus";

echo "<div class='Kopf'>";
echo "<div class='Ebene'>" . $ebname . " &nbsp; <a href='" . $elink . "'>zum " . $othername . "</a></div>";
echo "<h1><a href='".$sname."?".$qeb."'>Liste aktualisieren</a></h1>";

if ($p1 != 1 ) // Show und Statistik
{
  echo "<h2><a href='".$sname."?".$qeb."&" . $add . "=1'>Artikel hinzufügen</a></h2>";
  echo "<h3><a href='".$sname."?".$qeb."&" . $add . "=2'>Statistik nach Datum</a> - <a href='".$sname."?".$qeb."&" . $add . "=4'>Statistik nach Anzahl</a></h3></div>";
}

if ($p1 != 0 ) // Immer das Feld anzeigen, außer beim Standard-List
{ 
  // Textfeld für die Filterfunktion erweitert (id="filterInput")
  // echo "</div><div class='Kopf'>Wert P1=".$p1."<br>";
  echo "</div><div class='Formular'>";
  echo "<form action='".$sname."?".$qeb."&".$mehr."=-1' method='post'>";
  echo "<p>Artikel: <input type='text' name='".$art."' id='filterInput' /></p>";
  echo "<input type='submit' value='Senden' />";
  echo "</form></div>";
}
 
echo "<div class='Liste'>";
if ($result->num_rows > 0) 
{
  if ($p1 == 1) // Add-Modus: Top-Artikel anzeigen
  {
	  echo "<h3>Top-Artikel</h3>";
	  $first=true;
	  for ($i = 0; $i < $anztop; $i++)
	  {
	    $row = $top_result->fetch_assoc();
	    if ($row != NULL)
	    {
		    echo "<a class='linkz4' href='".$sname."?".$qeb."&";
				// Im Add-Modus wird der Parameter 'einfuegen' genutzt
				echo $mehr . "=" . $row["id"] . "'>";
				if ($first==false)
				  echo "&nbsp;-&nbsp;";
				$first=false;
				echo $row["Titel"] . " </a>";
	     }
	  }
  }
  if ($p1 == 1) // Nur im Add-Modus
	  echo "<h3>Alle Artikel in alphabetischer Reihenfolge</h3>";
  
  // Alle Einträge ausgeben
  $first=true;
  while($row = $result->fetch_assoc()) 
  {
    if ($p1 == 2 || $p1 == 4) // Statistik
    {
    	echo "<li>";
    	echo "<a href='".$sname."?".$qeb."&";
			echo $mehr . "=" . $row["id"] . "'>";
			echo $row["Titel"] ."</a> (". $row["Wieoft"] . "x, last: ".$row["LastUsed"] .")";
    	echo "</li>";
    }
    else
    {
		  // Link mit variabler Fontgröße
		  echo "<a class='";
		  $fnsize = round(5 * $row["Wieoft"] / $highest);
		  switch ($fnsize)
		  {
		  	case 0:
		  	case 1:
		  		echo "linkz2";
		  		break;
		  	case 2:
		  	case 3:
		  		echo "linkz3";
		  		break;
		  	case 4:
		  		echo "linkz4";
		  		break;
		  	case 5:
		  	default:
		  		echo "linkz5";
		  }
		  echo "' href='".$sname."?".$qeb."&";
			// Im Show-Modus wird der Parameter 'gekauft' genutzt, ansonsten 'einfuegen'
			if ($p1 == 0)
				echo $gek . "=" . $row["id"] . "'>";
			else
				echo $mehr . "=" . $row["id"] . "'>";
		  if (!$first)
		  {
		    echo "&nbsp;-&nbsp; ";
		  }
		  $first=false;
	 		echo $row["Titel"] ." </a>";
		}
	}

} 
else 
{
  echo "Keine Einträge";
} 

echo "</div>";

// Wenn wir uns im Add-Modus befinden, binden wir ein JavaScript ein, das beim Tippen im Textfeld die Liste filtert.
if ($p1 == 1) {
    echo "<script>
    document.addEventListener('DOMContentLoaded', function() {
        var inputField = document.getElementById('filterInput');
        var listContainer = document.querySelector('.Liste');
        inputField.addEventListener('input', function() {
            var filter = inputField.value.toLowerCase();
            // Wähle alle Links und Listeneinträge in der Liste aus
            var items = listContainer.querySelectorAll('a, li');

          var firstVisible = true; // Um den ersten Bindestrich zu unterdrücken

          items.forEach(function(item) {
            var text = item.textContent.toLowerCase();
            var isVisible = text.includes(filter);

            item.style.display = isVisible ? '' : 'none';

            // Ersten Bindestrich entfernen
            if (isVisible) {
                if (!firstVisible && !item.textContent.startsWith(' - ')) {
                    item.textContent = ' - ' + item.textContent.trim(); 
                }
                if (firstVisible) {
                    item.textContent = item.textContent.replace(/^ - /, '');
                }
                firstVisible = false;
            }
          });
        });
      });
    </script>";
}

// Aufräumen
$conn->close();
echo "</body></html>";

