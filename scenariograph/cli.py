"""Command-line interface for ScenarioGraph."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich import print as rprint

from .loader import load_taxonomy, load_odd, load_tests, get_file_hashes
from .taxonomy import build_graph, get_levels, ancestors, descendants, node_attrs
from .coverage import compute_coverage
from .report import write_json_report, write_html_report
from .odd import check_test_odd_compatibility

app = typer.Typer(help="ScenarioGraph: Config-driven autonomous driving scenario coverage validator")
console = Console()


@app.command()
def validate(
    taxonomy: Path = typer.Option(..., "--taxonomy", "-t", help="Path to taxonomy YAML file"),
    odd: Path = typer.Option(..., "--odd", "-o", help="Path to ODD YAML file"),
    tests: Path = typer.Option(..., "--tests", help="Path to tests YAML file"),
    risk_threshold: str = typer.Option("medium", "--risk-threshold", help="Minimum risk level (low/medium/high)"),
    outdir: Path = typer.Option(Path("reports"), "--outdir", help="Output directory for reports"),
    min_tests_per_high_risk: int = typer.Option(1, "--min-tests-per-high-risk", help="Minimum tests per high-risk node"),
    require_variations: Optional[str] = typer.Option(None, "--require-variations", help="Required variations (e.g., 'time_of_day=day,night')"),
):
    """Validate scenario coverage and generate reports."""
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        # Load configurations
        task1 = progress.add_task("Loading taxonomy...", total=None)
        taxonomy_config = load_taxonomy(taxonomy)
        progress.update(task1, description="Loading ODD...")
        
        task2 = progress.add_task("Loading ODD...", total=None)
        odd_config = load_odd(odd)
        progress.update(task2, description="Loading tests...")
        
        task3 = progress.add_task("Loading tests...", total=None)
        tests_config = load_tests(tests)
        progress.update(task3, description="Building graph...")
        
        # Build graph
        task4 = progress.add_task("Building taxonomy graph...", total=None)
        graph = build_graph(taxonomy_config)
        progress.update(task4, description="Computing coverage...")
        
        # Compute coverage
        task5 = progress.add_task("Computing coverage...", total=None)
        required_nodes, covered_nodes, missing_nodes, covered_by, policy_violations = compute_coverage(
            graph, odd_config, tests_config, risk_threshold, min_tests_per_high_risk, require_variations
        )
        progress.update(task5, description="Generating reports...")
        
        # Get file hashes
        file_hashes = get_file_hashes(taxonomy, odd, tests)
        
        # Generate reports
        task6 = progress.add_task("Writing reports...", total=None)
        write_json_report(outdir, required_nodes, covered_nodes, missing_nodes, 
                         covered_by, policy_violations, graph, odd_config, file_hashes)
        write_html_report(outdir, required_nodes, covered_nodes, missing_nodes, 
                         covered_by, policy_violations, graph, odd_config, file_hashes)
        
        progress.update(task6, description="Complete!")
    
    # Display summary
    console.print("\n[bold green]✓ Coverage analysis complete![/bold green]\n")
    
    # Summary table
    table = Table(title="Coverage Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="magenta")
    table.add_column("Percentage", style="green")
    
    total_nodes = len(graph.nodes())
    coverage_pct = (len(covered_nodes) / len(required_nodes) * 100) if required_nodes else 100
    
    table.add_row("Total Nodes", str(total_nodes), "100%")
    table.add_row("Required Nodes", str(len(required_nodes)), f"{len(required_nodes)/total_nodes*100:.1f}%")
    table.add_row("Covered Nodes", str(len(covered_nodes)), f"{coverage_pct:.1f}%")
    table.add_row("Missing Nodes", str(len(missing_nodes)), f"{len(missing_nodes)/len(required_nodes)*100:.1f}%" if required_nodes else "0%")
    
    console.print(table)
    
    # Policy violations
    if policy_violations:
        console.print("\n[bold yellow]⚠ Policy Violations:[/bold yellow]")
        for policy, violations in policy_violations.items():
            console.print(f"\n[bold]{policy}:[/bold] {len(violations)} violations")
            for violation in violations[:3]:  # Show first 3
                console.print(f"  • {violation}")
            if len(violations) > 3:
                console.print(f"  ... and {len(violations) - 3} more")
    
    # Test-ODD compatibility warnings
    console.print("\n[bold blue]Checking test-ODD compatibility...[/bold blue]")
    warnings_count = 0
    for test in tests_config.tests:
        warnings = check_test_odd_compatibility(test.env.dict(), odd_config)
        if warnings:
            warnings_count += len(warnings)
            console.print(f"[yellow]Test {test.id}:[/yellow] {'; '.join(warnings)}")
    
    if warnings_count == 0:
        console.print("[green]✓ All tests are compatible with ODD[/green]")
    else:
        console.print(f"[yellow]⚠ {warnings_count} compatibility warnings found[/yellow]")
    
    console.print(f"\n[bold]Reports written to:[/bold] {outdir.absolute()}")


@app.command()
def print_graph(
    taxonomy: Path = typer.Option(..., "--taxonomy", "-t", help="Path to taxonomy YAML file"),
):
    """Print taxonomy graph structure."""
    
    console.print("[bold blue]Loading taxonomy...[/bold blue]")
    taxonomy_config = load_taxonomy(taxonomy)
    
    console.print("[bold blue]Building graph...[/bold blue]")
    graph = build_graph(taxonomy_config)
    
    console.print("[bold blue]Analyzing structure...[/bold blue]")
    levels = get_levels(graph)
    
    # Print graph structure
    console.print("\n[bold green]Taxonomy Graph Structure:[/bold green]\n")
    
    for level, nodes in sorted(levels.items()):
        console.print(f"[bold cyan]Level {level}:[/bold cyan] {', '.join(nodes)}")
    
    # Print node details
    console.print("\n[bold green]Node Details:[/bold green]\n")
    
    table = Table()
    table.add_column("ID", style="cyan")
    table.add_column("Risk", style="magenta")
    table.add_column("Likelihood", style="yellow")
    table.add_column("Tags", style="green")
    table.add_column("Children", style="blue")
    
    for node_id in sorted(graph.nodes()):
        attrs = graph.nodes[node_id]
        children = list(graph.successors(node_id))
        
        table.add_row(
            node_id,
            attrs.get('risk', 'low'),
            attrs.get('likelihood', 'rare'),
            ', '.join(attrs.get('tags', [])),
            ', '.join(children) if children else '-'
        )
    
    console.print(table)


@app.command()
def explain(
    node: str = typer.Argument(..., help="Node ID to explain"),
    taxonomy: Path = typer.Option(..., "--taxonomy", "-t", help="Path to taxonomy YAML file"),
):
    """Explain a specific node and its relationships."""
    
    console.print(f"[bold blue]Loading taxonomy and analyzing node '{node}'...[/bold blue]")
    
    taxonomy_config = load_taxonomy(taxonomy)
    graph = build_graph(taxonomy_config)
    
    try:
        # Get node attributes
        attrs = node_attrs(graph, node)
        
        # Get ancestors and descendants
        ancestor_nodes = ancestors(graph, node)
        descendant_nodes = descendants(graph, node)
        
        # Display node information
        console.print(f"\n[bold green]Node: {node}[/bold green]\n")
        
        info_table = Table()
        info_table.add_column("Property", style="cyan")
        info_table.add_column("Value", style="magenta")
        
        info_table.add_row("Risk", attrs.get('risk', 'low'))
        info_table.add_row("Likelihood", attrs.get('likelihood', 'rare'))
        info_table.add_row("Tags", ', '.join(attrs.get('tags', [])))
        info_table.add_row("Attributes", str(attrs.get('attrs', {})))
        
        console.print(info_table)
        
        # Display relationships
        if ancestor_nodes:
            console.print(f"\n[bold green]Ancestors ({len(ancestor_nodes)}):[/bold green] {', '.join(sorted(ancestor_nodes))}")
        else:
            console.print("\n[bold green]Ancestors:[/bold green] None (root node)")
        
        if descendant_nodes:
            console.print(f"\n[bold green]Descendants ({len(descendant_nodes)}):[/bold green] {', '.join(sorted(descendant_nodes))}")
        else:
            console.print("\n[bold green]Descendants:[/bold green] None (leaf node)")
        
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
