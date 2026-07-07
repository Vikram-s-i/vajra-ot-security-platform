import { useState, useRef, useEffect } from "react";

interface Node {
  id: string;
  label: string;
  type: "user" | "group" | "computer" | "service";
  x: number;
  y: number;
  authorityScore: number;
  isDomainAdmin?: boolean;
}

interface Edge {
  from: string;
  to: string;
  riskWeight: number;
}

const mockNodes: Node[] = [
  { id: "DA", label: "DOMAIN_ADMINS", type: "group", x: 400, y: 300, authorityScore: 1.0, isDomainAdmin: true },
  { id: "IT", label: "IT_ADMINS", type: "group", x: 300, y: 200, authorityScore: 0.85 },
  { id: "JS", label: "JSMITH", type: "user", x: 200, y: 150, authorityScore: 0.6 },
  { id: "SVC", label: "SVC_DB_PROD", type: "service", x: 250, y: 350, authorityScore: 0.75 },
  { id: "WKS", label: "WKS-042", type: "computer", x: 500, y: 200, authorityScore: 0.4 },
  { id: "BO", label: "BACKUP_OPERATOR", type: "user", x: 350, y: 450, authorityScore: 0.7 },
];

const mockEdges: Edge[] = [
  { from: "JS", to: "IT", riskWeight: 8.5 },
  { from: "IT", to: "DA", riskWeight: 9.2 },
  { from: "SVC", to: "DA", riskWeight: 9.4 },
  { from: "BO", to: "DA", riskWeight: 7.8 },
  { from: "WKS", to: "IT", riskWeight: 5.2 },
];

const nodeColors = {
  user: "#4A6FA5",
  group: "#6B4F8C",
  computer: "#4A4A4A",
  service: "#8C6B2F"
};

export function GraphExplorer({ onNodeSelect }: { onNodeSelect: (node: Node) => void }) {
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const [showBlastRadius, setShowBlastRadius] = useState(false);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    canvas.width = canvas.offsetWidth * window.devicePixelRatio;
    canvas.height = canvas.offsetHeight * window.devicePixelRatio;
    ctx.scale(window.devicePixelRatio, window.devicePixelRatio);

    const width = canvas.offsetWidth;
    const height = canvas.offsetHeight;

    ctx.clearRect(0, 0, width, height);

    ctx.save();
    ctx.translate(pan.x, pan.y);
    ctx.scale(zoom, zoom);

    mockEdges.forEach((edge) => {
      const fromNode = mockNodes.find((n) => n.id === edge.from);
      const toNode = mockNodes.find((n) => n.id === edge.to);
      if (!fromNode || !toNode) return;

      ctx.beginPath();
      ctx.moveTo(fromNode.x, fromNode.y);
      ctx.lineTo(toNode.x, toNode.y);

      if (edge.riskWeight > 7) {
        ctx.strokeStyle = "#C0392B";
        ctx.lineWidth = 2;
      } else if (edge.riskWeight >= 4) {
        ctx.strokeStyle = "#8C6B2F";
        ctx.lineWidth = 1.5;
      } else {
        ctx.strokeStyle = "#2A2A2A";
        ctx.lineWidth = 0.5;
      }

      ctx.stroke();
    });

    if (showBlastRadius && selectedNode) {
      const node = mockNodes.find((n) => n.id === selectedNode);
      if (node) {
        [60, 120, 180].forEach((radius, idx) => {
          ctx.beginPath();
          ctx.arc(node.x, node.y, radius, 0, Math.PI * 2);
          ctx.strokeStyle = idx === 0 ? "#C0392B" : idx === 1 ? "#E07B39" : "#C9A84C";
          ctx.setLineDash([5, 5]);
          ctx.lineWidth = 1;
          ctx.stroke();
          ctx.setLineDash([]);
        });
      }
    }

    mockNodes.forEach((node) => {
      const size = 4 + node.authorityScore * 12;

      ctx.beginPath();
      ctx.arc(node.x, node.y, size, 0, Math.PI * 2);

      if (node.isDomainAdmin) {
        ctx.fillStyle = "#C0392B";
      } else {
        ctx.fillStyle = nodeColors[node.type];
      }
      ctx.fill();

      if (selectedNode === node.id) {
        ctx.strokeStyle = "#D4A853";
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      if (hoveredNode === node.id || selectedNode === node.id) {
        ctx.fillStyle = "#6B6B6B";
        ctx.font = "10px 'JetBrains Mono'";
        ctx.fillText(node.label, node.x + size + 5, node.y + 3);
      }
    });

    ctx.restore();
  }, [selectedNode, hoveredNode, showBlastRadius, pan, zoom]);

  const handleMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left - pan.x) / zoom;
    const y = (e.clientY - rect.top - pan.y) / zoom;

    const clickedNode = mockNodes.find((node) => {
      const size = 4 + node.authorityScore * 12;
      const distance = Math.sqrt((x - node.x) ** 2 + (y - node.y) ** 2);
      return distance <= size;
    });

    if (clickedNode) {
      setSelectedNode(clickedNode.id);
      setShowBlastRadius(true);
      onNodeSelect(clickedNode);
    } else {
      setIsDragging(true);
      setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
    }
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    if (isDragging) {
      setPan({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y
      });
      return;
    }

    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left - pan.x) / zoom;
    const y = (e.clientY - rect.top - pan.y) / zoom;

    const hovered = mockNodes.find((node) => {
      const size = 4 + node.authorityScore * 12;
      const distance = Math.sqrt((x - node.x) ** 2 + (y - node.y) ** 2);
      return distance <= size;
    });

    setHoveredNode(hovered?.id || null);
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleWheel = (e: React.WheelEvent<HTMLCanvasElement>) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    setZoom((prev) => Math.max(0.5, Math.min(2, prev * delta)));
  };

  return (
    <div className="flex-1 h-full bg-[#0A0A0A] relative">
      <canvas
        ref={canvasRef}
        className="w-full h-full cursor-move"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onWheel={handleWheel}
      />
    </div>
  );
}
