KICAD_PRO:=$(wildcard *.kicad_pro)
PROJECT:=$(basename $(KICAD_PRO))
SCH=${PROJECT}.kicad_sch
PCB=${PROJECT}.kicad_pcb
GERBERS=gerber

all:
	kicad-cli sch export pdf ${SCH}
	kicad-cli sch export bom --fields 'manf#,$${QUANTITY},Reference,	Value,Footprint' --group-by 'manf#' -o bom_manf.csv ${SCH}
	kicad-cli sch export bom --fields 'Reference,manf#,$${QUANTITY},Value,Footprint' --group-by Value -o bom_value.csv ${SCH}
	kicad-cli sch export bom --fields 'Reference,manf#,Value,Footprint' -o bom.csv ${SCH}
	kicad-cli sch erc ${SCH}
	rm -rf tmp
	mkdir tmp
	kicad-cli pcb export pdf -o tmp/0.pdf --layers F.Cu,F.Silkscreen,Edge.Cuts ${PCB}
	kicad-cli pcb export pdf -o tmp/1.pdf --layers In1.Cu,F.Mask,F.Fab,Edge.Cuts ${PCB}
	kicad-cli pcb export pdf -o tmp/2.pdf --layers In2.Cu,F.Mask,F.Fab,Edge.Cuts ${PCB}
	kicad-cli pcb export pdf -o tmp/3.pdf --layers B.Cu,F.Fab,Edge.Cuts ${PCB}
	kicad-cli pcb export pdf -o tmp/4.pdf --layers F.Fab,Edge.Cuts ${PCB}
	kicad-cli pcb export pdf -o tmp/5.pdf --layers User.Drawings,F.Mask,Edge.Cuts ${PCB}
	pdfunite tmp/* ${PROJECT}.pcb.pdf 
	rm -rf tmp

	kicad-cli sch erc --exit-code-violations ${SCH}
	kicad-cli pcb drc \
	--format json \
	--severity-all \
	--schematic-parity \
	--exit-code-violations \
	--output drc-results.json \
	${PCB}

	rm -f "${PROJECT}.zip" 
	kicad-cli pcb export gerbers \
  		--output "${GERBERS}/" \
  		--layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
  		--subtract-soldermask \
  		--check-zones \
  		--no-x2 \
  		"${PCB}"
	kicad-cli pcb export drill \
		--output "${GERBERS}/" \
		--format excellon \
		--drill-origin absolute \
		--excellon-units mm \
		--excellon-zeros-format decimal \
		--excellon-oval-format alternate \
		--generate-map \
		--map-format gerberx2 \
		"${PCB}"
	zip -j "${PROJECT}.zip" "${GERBERS}"/*
